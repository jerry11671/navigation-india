from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

from redis.exceptions import ResponseError
from sqlalchemy import select

from app.core.crypto import encrypt_json
from app.core.database import AsyncSessionLocal
from app.core.redis import get_redis_client
from app.core.throttler import check_and_reserve
from app.models.comms import DeliveryStatus, NotificationCategory, NotificationLog, Template, UserDevice
from app.services.fcm_provider import send_silent_multicast

logger = logging.getLogger(__name__)


_STREAM_KEY = "comms:events:stream"
_GROUP_NAME = "comms:events:group"


@dataclass(frozen=True)
class StreamEvent:
    user_id: str
    category: str
    template_slug: str
    variables: Dict[str, Any]
    deep_link: str
    click_action: str
    enqueued_at_ms: Optional[int] = None


def _safe_int(value: Any) -> Optional[int]:
    try:
        if value is None:
            return None
        return int(value)
    except Exception:
        return None


def _coerce_str(value: Any) -> str:
    return str(value or "").strip()


def _coerce_category(value: Any) -> NotificationCategory:
    raw = value
    if hasattr(raw, "value"):
        raw = getattr(raw, "value")
    text = str(raw or "").strip().upper()
    try:
        return NotificationCategory(text)
    except Exception:
        return NotificationCategory.INFO


def _chunked(items: List[str], size: int) -> Iterable[List[str]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def _sanitize_variables(variables: Any) -> Dict[str, Any]:
    if variables is None:
        return {}

    if isinstance(variables, str):
        try:
            variables = json.loads(variables)
        except Exception:
            return {}

    if not isinstance(variables, dict):
        return {}

    clean: Dict[str, Any] = {}

    for k, v in variables.items():
        key = str(k or "").strip()
        if not key:
            continue
        if v is None:
            continue
        if isinstance(v, (dict, list)):
            clean[key] = v
        else:
            value = str(v)
            if len(value) > 2048:
                value = value[:2048]
            clean[key] = value

    return clean


def _render_text(template_text: str, variables: Dict[str, Any]) -> str:
    if not template_text:
        return ""

    class _SafeDict(dict):
        def __missing__(self, key: str) -> str:  # type: ignore[override]
            return "{" + str(key) + "}"

    try:
        return str(template_text).format_map(_SafeDict(variables))
    except Exception:
        return str(template_text)


def _choose_template_variant(versions: Any, language: str) -> Dict[str, Any]:
    if not isinstance(versions, dict):
        return {}

    lang = (language or "").strip().lower() or "en"

    entry = versions.get(lang)
    if isinstance(entry, dict):
        return entry

    entry = versions.get("en")
    if isinstance(entry, dict):
        return entry

    for _, v in versions.items():
        if isinstance(v, dict):
            return v

    return {}


def _parse_event(fields: Dict[str, Any]) -> Optional[StreamEvent]:
    payload: Dict[str, Any] = dict(fields or {})

    if "payload" in payload and isinstance(payload.get("payload"), str):
        try:
            parsed = json.loads(payload["payload"])
            if isinstance(parsed, dict):
                payload = parsed
        except Exception:
            pass

    user_id = _coerce_str(payload.get("user_id") or payload.get("userId") or payload.get("sub"))
    template_slug = _coerce_str(payload.get("template_slug") or payload.get("template") or payload.get("slug"))
    category = _coerce_str(payload.get("category") or payload.get("notification_category") or "INFO")

    if not user_id or not template_slug:
        return None

    deep_link = _coerce_str(payload.get("deep_link") or payload.get("deeplink") or "")
    click_action = _coerce_str(payload.get("click_action") or payload.get("clickAction") or "FLUTTER_NOTIFICATION_CLICK")

    variables = _sanitize_variables(payload.get("variables") or payload.get("vars") or {})

    enqueued_at_ms = _safe_int(payload.get("enqueued_at_ms") or payload.get("enqueuedAtMs") or payload.get("ts_ms"))

    return StreamEvent(
        user_id=user_id,
        category=category,
        template_slug=template_slug,
        variables=variables,
        deep_link=deep_link,
        click_action=click_action,
        enqueued_at_ms=enqueued_at_ms,
    )


class StreamConsumer:
    def __init__(
        self,
        *,
        stream_key: str = _STREAM_KEY,
        group_name: str = _GROUP_NAME,
        consumer_name: Optional[str] = None,
        block_ms: int = 2000,
        read_count: int = 25,
    ) -> None:
        self._stream_key = stream_key
        self._group_name = group_name
        self._consumer_name = (consumer_name or f"consumer:{uuid.uuid4().hex[:8]}").strip()
        self._block_ms = int(block_ms)
        self._read_count = int(read_count)
        self._stop_event = asyncio.Event()
        self._group_ready = False

    async def stop(self) -> None:
        self._stop_event.set()

    async def _ensure_group(self) -> None:
        client = await get_redis_client()
        if client is None:
            return

        try:
            await client.xgroup_create(self._stream_key, self._group_name, id="0-0", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" in str(exc):
                self._group_ready = True
                return
            raise

        self._group_ready = True

    async def run(self) -> None:
        while not self._stop_event.is_set():
            client = await get_redis_client()
            if client is None:
                self._group_ready = False
                await asyncio.sleep(2)
                continue

            if not self._group_ready:
                try:
                    await self._ensure_group()
                except Exception:
                    await asyncio.sleep(1)
                    continue

            try:
                resp = await client.xreadgroup(
                    groupname=self._group_name,
                    consumername=self._consumer_name,
                    streams={self._stream_key: ">"},
                    count=self._read_count,
                    block=self._block_ms,
                )
            except Exception as exc:
                if "NOGROUP" in str(exc):
                    self._group_ready = False
                await asyncio.sleep(1)
                continue

            if not resp:
                continue

            for _, messages in resp:
                for message_id, fields in messages:
                    try:
                        ok = await self._process_message(message_id=message_id, fields=fields)
                    except Exception:
                        ok = False

                    if ok:
                        try:
                            await client.xack(self._stream_key, self._group_name, message_id)
                        except Exception:
                            continue

    async def _process_message(self, *, message_id: str, fields: Dict[str, Any]) -> bool:
        event = _parse_event(fields)
        if event is None:
            return True

        decision = await check_and_reserve(event.user_id, event.category)
        now_ms = int(time.time() * 1000)
        delivery_latency_ms: Optional[int] = None
        if event.enqueued_at_ms is not None and event.enqueued_at_ms > 0:
            delivery_latency_ms = max(0, now_ms - int(event.enqueued_at_ms))

        notification_id = uuid.uuid4()
        category_enum = _coerce_category(event.category)

        async with AsyncSessionLocal() as db:
            template = await db.get(Template, event.template_slug)

            if template is None:
                content = {
                    "template_slug": event.template_slug,
                    "category": category_enum.value,
                    "deep_link": event.deep_link,
                    "click_action": event.click_action,
                    "variables": event.variables,
                    "error": "template_not_found",
                }
                log = NotificationLog(
                    id=notification_id,
                    user_id=event.user_id,
                    category=category_enum,
                    content_encrypted=encrypt_json(content),
                    delivery_status=DeliveryStatus.FAILED,
                    error_code="template_not_found",
                    delivery_latency_ms=delivery_latency_ms,
                )
                db.add(log)
                await db.commit()
                return True

            devices = (
                await db.execute(select(UserDevice).where(UserDevice.user_id == event.user_id))
            ).scalars().all()

            if not devices:
                content = {
                    "template_slug": event.template_slug,
                    "category": category_enum.value,
                    "deep_link": event.deep_link,
                    "click_action": event.click_action,
                    "variables": event.variables,
                    "error": "no_devices",
                }
                log = NotificationLog(
                    id=notification_id,
                    user_id=event.user_id,
                    category=category_enum,
                    content_encrypted=encrypt_json(content),
                    delivery_status=DeliveryStatus.FAILED,
                    error_code="no_devices",
                    delivery_latency_ms=delivery_latency_ms,
                )
                db.add(log)
                await db.commit()
                return True

            if not decision.allowed:
                content = {
                    "template_slug": event.template_slug,
                    "category": category_enum.value,
                    "deep_link": event.deep_link,
                    "click_action": event.click_action,
                    "variables": event.variables,
                    "suppressed": True,
                    "throttle": {
                        "normalized_category": decision.normalized_category,
                        "redis_key": decision.redis_key,
                        "current_count": decision.current_count,
                        "limit": decision.limit,
                        "window_seconds": decision.window_seconds,
                    },
                }
                log = NotificationLog(
                    id=notification_id,
                    user_id=event.user_id,
                    category=category_enum,
                    content_encrypted=encrypt_json(content),
                    delivery_status=DeliveryStatus.SKIPPED_THROTTLE,
                    error_code=None,
                    delivery_latency_ms=delivery_latency_ms,
                )
                db.add(log)
                await db.commit()
                return True

            tokens_by_lang: Dict[str, List[str]] = {}
            for device in devices:
                token = _coerce_str(device.fcm_token)
                if not token:
                    continue
                lang = _coerce_str(device.language_pref).lower() or "en"
                tokens_by_lang.setdefault(lang, []).append(token)

            if not tokens_by_lang:
                content = {
                    "template_slug": event.template_slug,
                    "category": category_enum.value,
                    "deep_link": event.deep_link,
                    "click_action": event.click_action,
                    "variables": event.variables,
                    "error": "no_tokens",
                }
                log = NotificationLog(
                    id=notification_id,
                    user_id=event.user_id,
                    category=category_enum,
                    content_encrypted=encrypt_json(content),
                    delivery_status=DeliveryStatus.FAILED,
                    error_code="no_tokens",
                    delivery_latency_ms=delivery_latency_ms,
                )
                db.add(log)
                await db.commit()
                return True

            rendered_by_lang: Dict[str, Dict[str, str]] = {}
            for lang in tokens_by_lang.keys():
                variant = _choose_template_variant(template.versions, lang)
                title_tpl = str(variant.get("title") or "")
                body_tpl = str(variant.get("body") or "")
                rendered_by_lang[lang] = {
                    "title": _render_text(title_tpl, event.variables),
                    "body": _render_text(body_tpl, event.variables),
                }

            content = {
                "template_slug": event.template_slug,
                "category": category_enum.value,
                "deep_link": event.deep_link,
                "click_action": event.click_action,
                "variables": event.variables,
                "rendered": rendered_by_lang,
            }

            log = NotificationLog(
                id=notification_id,
                user_id=event.user_id,
                category=category_enum,
                content_encrypted=encrypt_json(content),
                delivery_status=DeliveryStatus.QUEUED,
                error_code=None,
                delivery_latency_ms=delivery_latency_ms,
            )
            db.add(log)
            await db.commit()

            any_success = False
            any_failure = False

            for lang, tokens in tokens_by_lang.items():
                rendered = rendered_by_lang.get(lang) or {}
                title = str(rendered.get("title") or "")
                body = str(rendered.get("body") or "")

                payload = {
                    "notification_id": str(notification_id),
                    "category": category_enum.value,
                    "template_slug": event.template_slug,
                    "click_action": event.click_action,
                    "deep_link": event.deep_link,
                    "title": title,
                    "body": body,
                    "language": lang,
                    "vars": json.dumps(event.variables, separators=(",", ":"), ensure_ascii=False),
                }

                for batch in _chunked(tokens, 500):
                    try:
                        result = await send_silent_multicast(tokens=batch, data=payload)
                    except Exception:
                        any_failure = True
                        continue

                    if result.success_count > 0:
                        any_success = True
                    if result.failure_count > 0:
                        any_failure = True

            if any_success:
                log.delivery_status = DeliveryStatus.SENT
                log.error_code = "fcm_partial_failure" if any_failure else None
            else:
                log.delivery_status = DeliveryStatus.FAILED
                log.error_code = "fcm_failed"

            await db.commit()

        return True

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, List, Tuple

from loguru import logger

from app.core.connections import ConnectionManager
from app.sentinel.detectives import run_all_detectives
from app.sentinel.judge import Judge
from app.sentinel.utils import extract_str, extract_timestamp_ms, try_parse_json


manager = ConnectionManager()
_judge = Judge(manager=manager)

_STREAMS: Tuple[str, ...] = ("stream:rides", "stream:wallet", "stream:senses")
_HISTORY_MAX_LEN = 100
_HISTORY_TTL_SECONDS = 172800


def _normalize_fields(fields: Any) -> Dict[str, Any]:
    if isinstance(fields, dict):
        out: Dict[str, Any] = {}
        for k, v in fields.items():
            key = str(k)
            out[key] = try_parse_json(v)
        payload = out.get("payload")
        if isinstance(payload, str):
            parsed = try_parse_json(payload)
            if isinstance(parsed, dict):
                out["payload"] = parsed
        return out

    parsed = try_parse_json(fields)
    if isinstance(parsed, dict):
        return parsed

    return {}


def _wrap_event(stream: str, entry_id: str, fields: Any) -> Dict[str, Any]:
    event = _normalize_fields(fields)
    event.setdefault("stream", stream)
    event.setdefault("stream_entry_id", entry_id)
    event.setdefault("timestamp_ms", extract_timestamp_ms(event, fallback_ms=int(time.time() * 1000)))
    return event


def _extract_actor_ids(event: Dict[str, Any]) -> List[str]:
    ids: List[str] = []
    for key in ("user_id", "rider_id", "customer_id", "passenger_id", "driver_id"):
        value = extract_str(event, key)
        if value and value not in ids:
            ids.append(value)
    return ids


def _is_wallet_credit(event: Dict[str, Any]) -> bool:
    et = extract_str(event, "event_type", "type", "action", "kind")
    if not et:
        return False
    return et.strip().upper() in {"WALLET_CREDIT", "WALLET_CREDIT_EVENT"}


async def _append_history(redis_client: Any, user_id: str, event: Dict[str, Any]) -> None:
    key = f"history:{user_id}"
    raw = json.dumps(event, default=str)

    def _do() -> None:
        pipe = redis_client.pipeline()
        pipe.lpush(key, raw)
        pipe.ltrim(key, 0, _HISTORY_MAX_LEN - 1)
        pipe.expire(key, _HISTORY_TTL_SECONDS)
        pipe.execute()

    await asyncio.to_thread(_do)


async def _load_history(redis_client: Any, user_id: str) -> List[Dict[str, Any]]:
    key = f"history:{user_id}"
    rows = await asyncio.to_thread(redis_client.lrange, key, 0, _HISTORY_MAX_LEN - 1)
    items: List[Dict[str, Any]] = []
    for row in rows or []:
        try:
            parsed = json.loads(row)
        except Exception:
            continue
        if isinstance(parsed, dict):
            items.append(parsed)
    return items


async def start_sentinel_watchtower_loop(stop_event: asyncio.Event) -> None:
    last_ids: Dict[str, str] = {s: "$" for s in _STREAMS}

    while not stop_event.is_set():
        try:
            redis_client = manager.get_redis_client()
            items = await asyncio.to_thread(redis_client.xread, streams=last_ids, block=1000, count=100)
            if not items:
                continue

            for stream, entries in items:
                stream_s = str(stream)
                for entry_id, fields in entries or []:
                    entry_id_s = str(entry_id)
                    last_ids[stream_s] = entry_id_s

                    event = _wrap_event(stream_s, entry_id_s, fields)
                    actor_ids = _extract_actor_ids(event)

                    for user_id in actor_ids:
                        try:
                            await _append_history(redis_client, user_id, event)
                            history = await _load_history(redis_client, user_id)
                            findings = run_all_detectives(user_id=user_id, event=event, history=history)
                            if findings:
                                await _judge.evaluate(
                                    redis_client=redis_client,
                                    user_id=user_id,
                                    findings=findings,
                                    event=event,
                                )
                        except Exception as e:
                            logger.error(f"sentinel evaluation error for user {user_id}: {e}")

                    if _is_wallet_credit(event):
                        logger.info(f"sentinel observed WALLET_CREDIT on {stream_s} entry {entry_id_s}")

        except Exception as e:
            logger.error(f"sentinel watchtower error: {e}")
            await asyncio.sleep(0.5)

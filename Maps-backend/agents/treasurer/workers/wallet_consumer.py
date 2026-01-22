from __future__ import annotations

import asyncio
import json
import os
from decimal import Decimal
from functools import partial
from typing import Any, Dict, Optional

from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import ResponseError
from redis.exceptions import TimeoutError as RedisTimeoutError

from agents.treasurer.services.wallet_engine import process_dividend
from shared.logger import logger
from shared.redis_client import get_redis


WALLET_CREDITS_STREAM = "stream:wallet"
WALLET_CREDITS_GROUP = "treasurer_group"
WALLET_CREDITS_DLQ = "DLQ_WalletCredits"


async def wallet_credits_consumer(
    executor,
    stream_name: str = WALLET_CREDITS_STREAM,
    group_name: str = WALLET_CREDITS_GROUP,
) -> None:
    consumer_name = _consumer_name()
    block_ms = int(os.getenv("TREASURER_WALLET_STREAM_BLOCK_MS", "1000"))
    batch_size = int(os.getenv("TREASURER_WALLET_STREAM_BATCH_SIZE", "10"))
    loop = asyncio.get_running_loop()

    logger.info(f"Wallet credits consumer started (stream={stream_name}, group={group_name}, consumer={consumer_name})")

    redis = await loop.run_in_executor(executor, get_redis)
    await loop.run_in_executor(executor, partial(_ensure_group, redis, stream_name, group_name))

    while True:
        try:
            items = await loop.run_in_executor(
                executor,
                partial(
                    redis.xreadgroup,
                    groupname=group_name,
                    consumername=consumer_name,
                    streams={stream_name: ">"},
                    count=batch_size,
                    block=block_ms,
                ),
            )

            if not items:
                continue

            for _, messages in items:
                for message_id, fields in messages:
                    msg_id = _coerce_str(message_id)

                    try:
                        event_type = _extract_event_type(fields)
                        if event_type != "WALLET_CREDIT":
                            await loop.run_in_executor(
                                executor,
                                partial(redis.xack, stream_name, group_name, msg_id),
                            )
                            continue

                        payload = _parse_payload(fields)
                        result = await loop.run_in_executor(
                            executor,
                            partial(
                                process_dividend,
                                user_id=payload["user_id"],
                                amount=payload["amount"],
                                reference_id=payload["reference_id"],
                                reason=payload.get("reason"),
                                ride_uuid=payload.get("ride_uuid"),
                                user_type=payload.get("user_type", "DRIVER"),
                                emit_event=False,
                            ),
                        )

                        if result.status in {"APPLIED", "SKIPPED_DUPLICATE"}:
                            await loop.run_in_executor(
                                executor,
                                partial(redis.xack, stream_name, group_name, msg_id),
                            )
                        else:
                            raise RuntimeError(f"Unhandled wallet dividend status: {result.status}")

                    except ValueError as exc:
                        await loop.run_in_executor(
                            executor,
                            partial(
                                _push_dlq,
                                redis,
                                msg_id,
                                fields,
                                str(exc),
                                stream_name,
                                group_name,
                            ),
                        )
                        await loop.run_in_executor(
                            executor,
                            partial(redis.xack, stream_name, group_name, msg_id),
                        )
                    except Exception as exc:
                        logger.error(f"Wallet credits consumer failed msg_id={msg_id}: {exc}")
                        await asyncio.sleep(0.5)

        except asyncio.CancelledError:
            raise
        except (RedisConnectionError, RedisTimeoutError) as exc:
            logger.warning(f"Redis unavailable in wallet credits consumer: {exc}")
            try:
                redis = await loop.run_in_executor(executor, get_redis)
                await loop.run_in_executor(executor, partial(_ensure_group, redis, stream_name, group_name))
            except Exception:
                pass
            await asyncio.sleep(2.0)
        except Exception as exc:
            logger.error(f"Unexpected error in wallet credits consumer: {exc}")
            await asyncio.sleep(2.0)


def _consumer_name() -> str:
    base = (os.getenv("HOSTNAME") or os.getenv("COMPUTERNAME") or "treasurer").strip() or "treasurer"
    return f"{base}:{os.getpid()}"


def _ensure_group(redis, stream_name: str, group_name: str) -> None:
    try:
        redis.xgroup_create(name=stream_name, groupname=group_name, id="0", mkstream=True)
    except ResponseError as exc:
        if "BUSYGROUP" in str(exc):
            return
        raise


def _push_dlq(
    redis,
    message_id: str,
    fields: Any,
    error: str,
    stream_name: str,
    group_name: str,
) -> None:
    payload = {
        "stream": stream_name,
        "group": group_name,
        "message_id": message_id,
        "fields": _safe_fields(fields),
        "error": error,
    }
    redis.lpush(WALLET_CREDITS_DLQ, json.dumps(payload, ensure_ascii=False, default=str))


def _extract_event_type(fields: Any) -> str:
    if not isinstance(fields, dict):
        return ""

    raw = (
        fields.get("event_type")
        or fields.get("type")
        or fields.get("action")
        or fields.get("kind")
        or fields.get("eventType")
    )
    return _coerce_str(raw).strip().upper()


def _parse_payload(fields: Any) -> Dict[str, Any]:
    if not isinstance(fields, dict):
        raise ValueError("invalid fields")

    normalized: Dict[str, Any] = {}
    for k, v in fields.items():
        normalized[_coerce_str(k)] = v

    user_id = _coerce_str(normalized.get("user_id") or normalized.get("uid"))
    reference_id = _coerce_str(normalized.get("reference_id") or normalized.get("ref"))
    amount_raw = normalized.get("amount")

    reason = normalized.get("reason")
    ride_uuid = normalized.get("ride_uuid")
    user_type_raw = normalized.get("user_type")

    payload_raw = normalized.get("payload")
    payload_obj: Optional[Dict[str, Any]] = None
    if isinstance(payload_raw, dict):
        payload_obj = payload_raw
    elif payload_raw is not None:
        try:
            payload_obj = json.loads(_coerce_str(payload_raw))
        except Exception:
            payload_obj = None

    if payload_obj:
        if reason is None and payload_obj.get("reason") is not None:
            reason = payload_obj.get("reason")
        if ride_uuid is None and payload_obj.get("ride_uuid") is not None:
            ride_uuid = payload_obj.get("ride_uuid")
        if user_type_raw is None and payload_obj.get("user_type") is not None:
            user_type_raw = payload_obj.get("user_type")
        if amount_raw is None and payload_obj.get("amount") is not None:
            amount_raw = payload_obj.get("amount")
        if reference_id == "" and payload_obj.get("reference_id") is not None:
            reference_id = _coerce_str(payload_obj.get("reference_id"))
        if user_id == "" and payload_obj.get("user_id") is not None:
            user_id = _coerce_str(payload_obj.get("user_id"))

    if not user_id:
        raise ValueError("user_id is required")
    if not reference_id:
        raise ValueError("reference_id is required")
    if amount_raw is None:
        raise ValueError("amount is required")

    try:
        amount = Decimal(str(_coerce_str(amount_raw)))
    except Exception:
        raise ValueError("invalid amount")

    out: Dict[str, Any] = {
        "user_id": user_id,
        "amount": amount,
        "reference_id": reference_id,
    }

    if reason is not None:
        out["reason"] = _coerce_str(reason)
    if ride_uuid is not None:
        out["ride_uuid"] = _coerce_str(ride_uuid)
    if user_type_raw is not None and _coerce_str(user_type_raw).strip():
        out["user_type"] = _coerce_str(user_type_raw).strip().upper()

    return out


def _safe_fields(fields: Any) -> Any:
    if isinstance(fields, dict):
        return {str(_coerce_str(k)): _coerce_str(v) for k, v in fields.items()}
    return fields


def _coerce_str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (bytes, bytearray)):
        try:
            return value.decode("utf-8")
        except Exception:
            return str(value)
    return str(value)

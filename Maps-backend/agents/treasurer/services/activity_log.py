from __future__ import annotations

from datetime import datetime
from typing import Any, Optional


PAYOUT_STATUS_BLOCKED = "BLOCKED"
PAYOUT_STATUS_ELIGIBLE = "ELIGIBLE"

_DEFAULT_TTL_SECONDS = 86400 * 3


def payout_status_key(date_str: str, driver_id: str) -> str:
    return f"driver:payout_status:{date_str}:{driver_id}"


def last_active_key(driver_id: str) -> str:
    return f"driver:last_active:{driver_id}"


def is_golden_hour(now: datetime) -> bool:
    return now.hour == 23 and now.minute >= 30


async def record_driver_activity(
    cache: Any,
    driver_id: str,
    now: Optional[datetime] = None,
    ttl_seconds: int = _DEFAULT_TTL_SECONDS,
) -> dict:
    ts = now or datetime.now()
    date_str = ts.date().isoformat()

    try:
        await cache.set(last_active_key(driver_id), ts.isoformat(), ttl=ttl_seconds)
    except Exception:
        pass

    status_key = payout_status_key(date_str, driver_id)

    if is_golden_hour(ts):
        try:
            await cache.set(status_key, PAYOUT_STATUS_BLOCKED, ttl=ttl_seconds)
        except Exception:
            pass
        return {
            "driver_id": driver_id,
            "date": date_str,
            "status": PAYOUT_STATUS_BLOCKED,
            "timestamp": ts.isoformat(),
        }

    try:
        existing = await cache.get(status_key)
    except Exception:
        existing = None

    if existing is None:
        try:
            await cache.set(status_key, PAYOUT_STATUS_ELIGIBLE, ttl=ttl_seconds)
        except Exception:
            pass
        return {
            "driver_id": driver_id,
            "date": date_str,
            "status": PAYOUT_STATUS_ELIGIBLE,
            "timestamp": ts.isoformat(),
        }

    status = _coerce_str(existing)
    if status.upper() == PAYOUT_STATUS_BLOCKED:
        final_status = PAYOUT_STATUS_BLOCKED
    else:
        final_status = PAYOUT_STATUS_ELIGIBLE

    return {
        "driver_id": driver_id,
        "date": date_str,
        "status": final_status,
        "timestamp": ts.isoformat(),
    }


def get_payout_status_sync(
    redis_client: Any,
    date_str: str,
    driver_id: str,
) -> Optional[str]:
    key = payout_status_key(date_str, driver_id)
    try:
        value = redis_client.get(key)
    except Exception:
        return None

    if value is None:
        return None

    return _coerce_str(value)


def is_driver_eligible_sync(
    redis_client: Any,
    date_str: str,
    driver_id: str,
    default: bool = True,
) -> bool:
    status = get_payout_status_sync(redis_client, date_str, driver_id)
    if status is None:
        return default
    return status.upper() != PAYOUT_STATUS_BLOCKED


def _coerce_str(value: Any) -> str:
    if isinstance(value, (bytes, bytearray)):
        try:
            return value.decode("utf-8")
        except Exception:
            return str(value)
    return str(value)

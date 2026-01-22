from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, Optional

from loguru import logger

from app.core.connections import ConnectionManager


manager = ConnectionManager()

_STREAM_MARKETING = "stream:marketing"
_EVENT_FLASH_OFFER = "FLASH_OFFER"
_MAXLEN = 10_000

_OFFER_TTL_SECONDS = 300


def _offer_dedupe_key(driver_id: str) -> str:
    return f"bridger:last_offer:{driver_id}"


async def publish_flash_offer(
    *,
    driver_id: str,
    zone_lat: float,
    zone_lon: float,
    eta_ms: int,
    zone_label: Optional[str] = None,
    discount_pct: float = 0.15,
    lead_time_minutes: int = 5,
) -> None:
    driver_id = str(driver_id or "").strip()
    if not driver_id:
        return

    now_ms = int(time.time() * 1000)
    label = str(zone_label or "your area").strip() or "your area"

    redis_client = manager.get_redis_client()
    dedupe_key = _offer_dedupe_key(driver_id)
    acquired = await asyncio.to_thread(redis_client.set, dedupe_key, str(now_ms), nx=True, ex=_OFFER_TTL_SECONDS)
    if not acquired:
        return

    pct = int(round(float(discount_pct) * 100))
    message = f"Ride from {label} in {int(lead_time_minutes)} mins for {pct}% OFF."

    payload: Dict[str, Any] = {
        "type": _EVENT_FLASH_OFFER,
        "event_type": _EVENT_FLASH_OFFER,
        "driver_id": driver_id,
        "zone": {"lat": float(zone_lat), "lon": float(zone_lon), "label": label},
        "discount_pct": float(discount_pct),
        "lead_time_minutes": int(lead_time_minutes),
        "eta_ms": int(eta_ms),
        "message": message,
        "timestamp_ms": int(now_ms),
    }

    fields: Dict[str, Any] = {
        "event_type": _EVENT_FLASH_OFFER,
        "driver_id": driver_id,
        "payload": json.dumps(payload, ensure_ascii=False, default=str),
        "timestamp_ms": str(now_ms),
    }

    try:
        await asyncio.to_thread(redis_client.xadd, _STREAM_MARKETING, fields, maxlen=_MAXLEN, approximate=True)
    except Exception as exc:
        logger.error(f"bridger publish error: {exc}")

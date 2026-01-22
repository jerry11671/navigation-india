import time
from typing import Any, Dict, Optional

from redis.exceptions import RedisError, TimeoutError as RedisTimeoutError
from shared.logger import logger

from agents.treasurer.fallback_engine import FareContext, SmartFallbackCalculator
from agents.treasurer.models import FareEstimate, NexusDataError
from agents.treasurer.nexus_client import NexusClient
from agents.treasurer.archive.legacy_math import FareCalculator, FareRule



_last_fallback_warning_ts: float = 0.0


def build_context(request: Dict[str, Any]) -> FareContext:
    trace_id = str(request.get("trace_id") or "").strip() or "unknown"
    vehicle_type = str(request.get("vehicle_type") or request.get("vehicle_code") or "auto")

    driver_sub = str(
        request.get("driver_sub")
        or request.get("driver_sub_tier")
        or request.get("driver_subscription")
        or "BASIC"
    )

    return FareContext(
        trace_id=trace_id,
        vehicle_type=vehicle_type,
        dist_km=float(request.get("dist_km") or 0),
        time_min=float(request.get("time_min") or 0),
        driver_sub=driver_sub,
        is_shadow=bool(request.get("is_shadow") or False),
        confirmed_time=bool(request.get("confirmed_time") or False),
    )


async def calculate_fare(request: Dict[str, Any]) -> FareEstimate:
    global _last_fallback_warning_ts

    ctx = build_context(request)
    trace_id = ctx.trace_id
    nexus_client = NexusClient()
    fallback = SmartFallbackCalculator()

    try:
        result = await nexus_client.get_fare_quote_async(trace_id, ctx)
        logger.info(f"Nexus Price: {result.total}")
        return result
    except (RedisError, RedisTimeoutError, NexusDataError, TimeoutError) as e:
        now = time.time()
        if now - _last_fallback_warning_ts >= 60:
            _last_fallback_warning_ts = now
            logger.warning(f"Nexus Unavailable ({e}). Using Smart Fallback.")
        return fallback.calculate(ctx)

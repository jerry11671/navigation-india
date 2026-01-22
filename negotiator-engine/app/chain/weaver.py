from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger

from app.chain.bridger import publish_flash_offer
from app.core.connections import ConnectionManager
from app.core.events import STREAM_CHAIN, STREAM_RIDES
from app.sentinel.utils import extract_str, extract_timestamp_ms, haversine_distance_m, iter_event_dicts, safe_float, safe_int, try_parse_json


manager = ConnectionManager()

_GEO_ACTIVE_AUCTIONS_KEY = "geo:active_auctions"

_EVENT_RIDE_STARTED = "RIDE_STARTED"
_EVENT_CHAIN_LOCKED = "CHAIN_LOCKED"

_LOOKAHEAD_BUFFER_MS = 5 * 60 * 1000

_SEARCH_RADIUS_KM = 3.0
_MAX_CANDIDATES = 50

_PROFIT_MARGIN = 0.10
_DEADHEAD_COST_PER_KM_INR = 10.0
_SCORE_THRESHOLD_INR = 5.0

_CHAIN_STATE_TTL_SECONDS = 172800
_STREAM_MAXLEN = 10_000


def _normalize_fields(fields: Any) -> Dict[str, Any]:
    if isinstance(fields, dict):
        out: Dict[str, Any] = {}
        for k, v in fields.items():
            out[str(k)] = try_parse_json(v)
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


def _extract_event_type(event: Dict[str, Any]) -> str:
    raw = extract_str(event, "event_type", "type", "action", "kind")
    return str(raw or "").strip().upper()


def _coerce_timestamp_ms(value: Any) -> Optional[int]:
    ts = safe_int(value)
    if ts is None:
        return None
    if ts < 10_000_000_000:
        ts = ts * 1000
    return int(ts)


def _extract_float(event: Dict[str, Any], *keys: str) -> Optional[float]:
    for d in iter_event_dicts(event):
        for key in keys:
            value = safe_float(d.get(key))
            if value is not None:
                return float(value)
    return None


def _extract_location(event: Dict[str, Any]) -> Optional[Tuple[float, float]]:
    lat = _extract_float(
        event,
        "dropoff_lat",
        "dest_lat",
        "destination_lat",
        "end_lat",
        "to_lat",
        "lat",
    )
    lon = _extract_float(
        event,
        "dropoff_lon",
        "dest_lon",
        "destination_lon",
        "end_lon",
        "to_lon",
        "lon",
        "lng",
    )
    if lat is not None and lon is not None:
        return float(lat), float(lon)

    for d in iter_event_dicts(event):
        for key in ("dropoff", "dest", "destination", "end_location", "end", "to"):
            nested = d.get(key)
            if not isinstance(nested, dict):
                continue
            n_lat = safe_float(nested.get("lat"))
            if n_lat is None:
                n_lat = safe_float(nested.get("latitude"))
            n_lon = safe_float(nested.get("lon"))
            if n_lon is None:
                n_lon = safe_float(nested.get("lng"))
            if n_lon is None:
                n_lon = safe_float(nested.get("longitude"))
            if n_lat is not None and n_lon is not None:
                return float(n_lat), float(n_lon)

    return None


def _extract_eta_ms(event: Dict[str, Any], *, event_ts_ms: int) -> int:
    for key in (
        "dropoff_eta_ms",
        "eta_ms",
        "dropoff_eta",
        "eta",
        "dropoff_ts_ms",
        "eta_ts_ms",
    ):
        raw = extract_str(event, key)
        ts = _coerce_timestamp_ms(raw)
        if ts is not None and ts > 0:
            return int(ts)

    mins = _extract_float(event, "eta_min", "eta_minutes", "duration_min", "trip_duration_min", "ride_duration_min")
    if mins is not None and mins > 0:
        return int(event_ts_ms + float(mins) * 60_000)

    seconds = _extract_float(event, "eta_s", "eta_seconds", "duration_s", "duration_sec")
    if seconds is not None and seconds > 0:
        return int(event_ts_ms + float(seconds) * 1000)

    return int(event_ts_ms + 20 * 60_000)


def _auction_state_key(auction_id: str) -> str:
    return f"auction:{auction_id}:state"


def _auction_lock_key(auction_id: str) -> str:
    return f"auction:{auction_id}:hard_lock"


def _driver_chain_state_key(driver_id: str) -> str:
    return f"chain:state:{driver_id}"


async def _read_auction_state(redis_client: Any, auction_id: str) -> Dict[str, Any]:
    raw = await asyncio.to_thread(redis_client.hgetall, _auction_state_key(auction_id))
    if not isinstance(raw, dict) or not raw:
        return {}
    out: Dict[str, Any] = {}
    for k, v in raw.items():
        out[str(k)] = try_parse_json(v)
    return out


def _derive_distance_km(state: Dict[str, Any]) -> Optional[float]:
    o_lat = safe_float(state.get("origin_lat"))
    o_lon = safe_float(state.get("origin_lon"))
    d_lat = safe_float(state.get("dest_lat"))
    d_lon = safe_float(state.get("dest_lon"))
    if None in (o_lat, o_lon, d_lat, d_lon):
        return None
    meters = haversine_distance_m(float(o_lat), float(o_lon), float(d_lat), float(d_lon))
    return float(meters) / 1000.0


def _estimate_fare_inr(distance_km: float) -> float:
    distance_km = max(0.1, float(distance_km))
    base_fare = 30.0
    rate_per_km = 12.0
    return float(base_fare + distance_km * rate_per_km)


def _extract_fare_inr(state: Dict[str, Any]) -> Optional[float]:
    for key in (
        "fare_inr",
        "rider_fare_inr",
        "estimated_fare_inr",
        "fare",
        "amount_inr",
        "price_inr",
    ):
        value = safe_float(state.get(key))
        if value is not None and value > 0:
            return float(value)
    return None


def _extract_expires_at_ms(state: Dict[str, Any]) -> Optional[int]:
    raw = state.get("expires_at")
    ts = _coerce_timestamp_ms(raw)
    return ts


async def _find_best_candidate(
    *,
    redis_client: Any,
    drop_lat: float,
    drop_lon: float,
    arrival_ms: int,
    exclude_ids: List[str],
) -> Optional[Dict[str, Any]]:
    def _geo_query() -> List[str]:
        result = redis_client.georadius(
            _GEO_ACTIVE_AUCTIONS_KEY,
            float(drop_lon),
            float(drop_lat),
            float(_SEARCH_RADIUS_KM),
            unit="km",
            count=int(_MAX_CANDIDATES),
        )
        out: List[str] = []
        for item in result or []:
            token = str(item).strip()
            if token:
                out.append(token)
        return out

    try:
        auction_ids = await asyncio.to_thread(_geo_query)
    except Exception:
        auction_ids = []

    best: Optional[Dict[str, Any]] = None
    best_score = float("-inf")

    for auction_id in auction_ids:
        if auction_id in exclude_ids:
            continue

        state = await _read_auction_state(redis_client, auction_id)
        if not state:
            continue

        status = str(state.get("status") or "").strip().upper()
        if status and status != "ACTIVE":
            continue

        reserved_for = str(state.get("reserved_driver_id") or state.get("hard_lock_driver_id") or "").strip()
        if reserved_for:
            continue

        expires_at_ms = _extract_expires_at_ms(state)
        if expires_at_ms is not None and int(expires_at_ms) < int(arrival_ms):
            continue

        origin_lat = safe_float(state.get("origin_lat"))
        origin_lon = safe_float(state.get("origin_lon"))
        if origin_lat is None or origin_lon is None:
            continue

        deadhead_km = float(haversine_distance_m(float(drop_lat), float(drop_lon), float(origin_lat), float(origin_lon))) / 1000.0
        deadhead_km = max(0.0, deadhead_km)
        detour_cost_inr = deadhead_km * float(_DEADHEAD_COST_PER_KM_INR)

        ride_distance_km = _derive_distance_km(state)
        if ride_distance_km is None:
            ride_distance_km = 6.5

        fare_inr = _extract_fare_inr(state)
        if fare_inr is None:
            fare_inr = _estimate_fare_inr(float(ride_distance_km))

        score = float(fare_inr) * float(_PROFIT_MARGIN) - float(detour_cost_inr)

        if score > best_score:
            best_score = score
            best = {
                "auction_id": auction_id,
                "score": float(score),
                "fare_inr": float(fare_inr),
                "deadhead_km": float(deadhead_km),
                "detour_cost_inr": float(detour_cost_inr),
                "pickup_lat": float(origin_lat),
                "pickup_lon": float(origin_lon),
                "expires_at_ms": int(expires_at_ms) if expires_at_ms is not None else None,
            }

    return best


async def _hard_lock_candidate(
    *,
    redis_client: Any,
    driver_id: str,
    candidate: Dict[str, Any],
    arrival_ms: int,
) -> bool:
    auction_id = str(candidate.get("auction_id") or "").strip()
    if not auction_id:
        return False

    now_ms = int(time.time() * 1000)
    ttl_seconds = 600
    expires_at_ms = candidate.get("expires_at_ms")
    if isinstance(expires_at_ms, int) and expires_at_ms > now_ms:
        ttl_seconds = max(30, int((int(expires_at_ms) - now_ms) / 1000))

    lock_key = _auction_lock_key(auction_id)
    acquired = await asyncio.to_thread(redis_client.set, lock_key, driver_id, nx=True, ex=ttl_seconds)
    if not acquired:
        return False

    state_key = _auction_state_key(auction_id)
    chain_key = _driver_chain_state_key(driver_id)

    payload: Dict[str, Any] = {
        "type": _EVENT_CHAIN_LOCKED,
        "event_type": _EVENT_CHAIN_LOCKED,
        "driver_id": driver_id,
        "next_auction_id": auction_id,
        "arrival_ms": int(arrival_ms),
        "score": float(candidate.get("score") or 0.0),
        "fare_inr": float(candidate.get("fare_inr") or 0.0),
        "deadhead_km": float(candidate.get("deadhead_km") or 0.0),
        "detour_cost_inr": float(candidate.get("detour_cost_inr") or 0.0),
        "timestamp_ms": int(now_ms),
    }

    fields: Dict[str, Any] = {
        "event_type": _EVENT_CHAIN_LOCKED,
        "driver_id": driver_id,
        "auction_id": auction_id,
        "payload": json.dumps(payload, default=str),
        "timestamp_ms": str(now_ms),
    }

    def _write() -> None:
        pipe = redis_client.pipeline()
        pipe.hset(
            state_key,
            mapping={
                "reserved_driver_id": driver_id,
                "reserved_at_ms": str(now_ms),
            },
        )
        pipe.hset(
            chain_key,
            mapping={
                "NEXT": auction_id,
                "locked_at_ms": str(now_ms),
                "arrival_ms": str(int(arrival_ms)),
                "score": str(float(candidate.get("score") or 0.0)),
            },
        )
        pipe.expire(chain_key, _CHAIN_STATE_TTL_SECONDS)
        pipe.xadd(STREAM_CHAIN, fields, maxlen=_STREAM_MAXLEN, approximate=True)
        pipe.execute()

    await asyncio.to_thread(_write)
    return True


async def _handle_ride_started(redis_client: Any, event: Dict[str, Any]) -> None:
    driver_id = str(extract_str(event, "driver_id") or "").strip()
    if not driver_id:
        return

    ride_id = str(extract_str(event, "ride_id", "auction_id", "ride_uuid") or "").strip()

    event_ts_ms = extract_timestamp_ms(event, fallback_ms=int(time.time() * 1000))

    dedupe_key = f"weaver:ride_started:{ride_id or event_ts_ms}:{driver_id}"
    acquired = await asyncio.to_thread(redis_client.set, dedupe_key, "1", nx=True, ex=_CHAIN_STATE_TTL_SECONDS)
    if not acquired:
        return

    location = _extract_location(event)
    if location is None and ride_id:
        state = await _read_auction_state(redis_client, ride_id)
        lat = safe_float(state.get("dest_lat"))
        lon = safe_float(state.get("dest_lon"))
        if lat is not None and lon is not None:
            location = (float(lat), float(lon))

    if location is None:
        return

    drop_lat, drop_lon = location

    eta_ms = _extract_eta_ms(event, event_ts_ms=event_ts_ms)
    arrival_ms = int(eta_ms + _LOOKAHEAD_BUFFER_MS)

    exclude = [ride_id] if ride_id else []
    candidate = await _find_best_candidate(
        redis_client=redis_client,
        drop_lat=float(drop_lat),
        drop_lon=float(drop_lon),
        arrival_ms=int(arrival_ms),
        exclude_ids=exclude,
    )

    if candidate is not None and float(candidate.get("score") or 0.0) >= float(_SCORE_THRESHOLD_INR):
        try:
            locked = await _hard_lock_candidate(
                redis_client=redis_client,
                driver_id=driver_id,
                candidate=candidate,
                arrival_ms=int(arrival_ms),
            )
        except Exception as e:
            logger.error(f"weaver lock error: {e}")
            locked = False

        if locked:
            return

    zone_label = extract_str(event, "dest_address", "dropoff_address", "destination_address")
    try:
        await publish_flash_offer(
            driver_id=driver_id,
            zone_lat=float(drop_lat),
            zone_lon=float(drop_lon),
            eta_ms=int(eta_ms),
            zone_label=zone_label,
        )
    except Exception as e:
        logger.error(f"weaver bridger error: {e}")


async def start_weaver_loop(stop_event: asyncio.Event) -> None:
    last_ids: Dict[str, str] = {STREAM_RIDES: "$"}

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

                    event = _normalize_fields(fields)
                    et = _extract_event_type(event)
                    if et != _EVENT_RIDE_STARTED:
                        continue

                    try:
                        await _handle_ride_started(redis_client, event)
                    except Exception as e:
                        logger.error(f"weaver handle error: {e}")

        except Exception as e:
            logger.error(f"weaver loop error: {e}")
            await asyncio.sleep(0.5)

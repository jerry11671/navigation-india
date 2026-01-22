from __future__ import annotations

import asyncio
import json
import time
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger

from app.agent.soul import AgentSoul, SoulStrategy
from app.core.connections import ConnectionManager
from app.core.events import (
    EVENT_AUCTION_CLEARED,
    EVENT_RIDE_REQUEST,
    PUBSUB_LIVE_NEGOTIATIONS,
    STREAM_RIDES,
)
from app.sentinel.utils import extract_str, haversine_distance_m, safe_float, try_parse_json
from app.singularity_engine import SingularityEngine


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


def _extract_auction_id(event: Dict[str, Any]) -> Optional[str]:
    raw = extract_str(event, "auction_id", "auctionId", "ride_uuid", "ride_id", "rideId")
    if raw is None:
        return None
    value = str(raw).strip()
    return value or None


def _float_or_none(v: Any) -> Optional[float]:
    return safe_float(v)


async def _read_auction_state(redis_client: Any, auction_id: str) -> Dict[str, Any]:
    key = f"auction:{auction_id}:state"
    data = await asyncio.to_thread(redis_client.hgetall, key)
    if not isinstance(data, dict):
        return {}
    out: Dict[str, Any] = {}
    for k, v in data.items():
        out[str(k)] = try_parse_json(v)
    return out


def _derive_distance_km(state: Dict[str, Any]) -> Optional[float]:
    o_lat = _float_or_none(state.get("origin_lat"))
    o_lon = _float_or_none(state.get("origin_lon"))
    d_lat = _float_or_none(state.get("dest_lat"))
    d_lon = _float_or_none(state.get("dest_lon"))
    if None in (o_lat, o_lon, d_lat, d_lon):
        return None
    meters = haversine_distance_m(float(o_lat), float(o_lon), float(d_lat), float(d_lon))
    return float(meters) / 1000.0


def _derive_duration_min(distance_km: float) -> float:
    distance_km = max(0.0, float(distance_km))
    if distance_km <= 0:
        return 6.0
    return max(6.0, distance_km * 2.6)


@dataclass
class Coliseum:
    manager: ConnectionManager
    engine: SingularityEngine

    agents_per_auction: int = 50
    auction_window_ms: int = 50
    stream: str = STREAM_RIDES

    async def run(self, stop_event: asyncio.Event) -> None:
        last_ids: Dict[str, str] = {self.stream: "$"}

        while not stop_event.is_set():
            try:
                redis_client = self.manager.get_redis_client()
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
                        if et != EVENT_RIDE_REQUEST:
                            continue

                        auction_id = _extract_auction_id(event)
                        if not auction_id:
                            continue

                        await self._handle_ride_request(redis_client=redis_client, auction_id=auction_id, event=event)

            except Exception as e:
                logger.error(f"coliseum loop error: {e}")
                await asyncio.sleep(0.5)

    async def _handle_ride_request(self, *, redis_client: Any, auction_id: str, event: Dict[str, Any]) -> None:
        lock_key = f"auction:{auction_id}:coliseum_lock"
        acquired = await asyncio.to_thread(redis_client.set, lock_key, "1", nx=True, ex=60)
        if not acquired:
            return

        state = await _read_auction_state(redis_client, auction_id)

        distance_km = _float_or_none(event.get("distance_km"))
        if distance_km is None:
            distance_km = _float_or_none(event.get("dist_km"))
        if distance_km is None:
            distance_km = _derive_distance_km(state)
        if distance_km is None:
            distance_km = 6.5

        duration_min = _float_or_none(event.get("duration_min"))
        if duration_min is None:
            duration_min = _float_or_none(event.get("time_min"))
        if duration_min is None:
            duration_min = _derive_duration_min(float(distance_km))

        surge_multiplier = _float_or_none(event.get("surge_multiplier"))
        if surge_multiplier is None:
            surge_multiplier = 1.0

        market_data: Dict[str, Any] = {
            "auction_id": auction_id,
            "distance_km": float(distance_km),
            "duration_min": float(duration_min),
            "surge_multiplier": float(surge_multiplier),
        }

        trace_id = (extract_str(event, "trace_id") or uuid.uuid4().hex[:16]).strip() or uuid.uuid4().hex[:16]

        souls: List[AgentSoul] = []
        soul_by_id: Dict[str, AgentSoul] = {}
        for i in range(int(self.agents_per_auction)):
            driver_id = f"ghost_{auction_id[:6]}_{i:02d}"
            strategy = SoulStrategy.HUNTER if (i % 2 == 0) else SoulStrategy.FLOW
            soul = AgentSoul(driver_id=driver_id, strategy=strategy)
            souls.append(soul)
            soul_by_id[driver_id] = soul

        start = time.perf_counter()
        candidates = [s.decide_bid(market_data) for s in souls]
        remaining = (float(self.auction_window_ms) / 1000.0) - (time.perf_counter() - start)
        if remaining > 0:
            await asyncio.sleep(remaining)

        resolution = self.engine.resolve(trace_id=trace_id, candidates=candidates, context={})

        winner_driver_id = str(resolution.get("winner_driver_id") or "").strip() or None

        cand_by_id: Dict[str, Dict[str, Any]] = {}
        for c in candidates:
            did = str(c.get("driver_id") or "").strip()
            if did:
                cand_by_id[did] = c

        ranked_driver_ids: List[str] = []
        scores = resolution.get("scores")
        if isinstance(scores, dict) and scores:
            try:
                ranked_driver_ids = sorted(
                    scores.keys(),
                    key=lambda k: float((scores.get(k) or {}).get("final_score") or 0.0),
                    reverse=True,
                )
            except Exception:
                ranked_driver_ids = list(scores.keys())

        if winner_driver_id is not None and winner_driver_id not in ranked_driver_ids:
            ranked_driver_ids.insert(0, winner_driver_id)

        if not ranked_driver_ids:
            ranked_driver_ids = list(cand_by_id.keys())

        selected: Optional[Dict[str, Any]] = None
        for did in ranked_driver_ids:
            cand = cand_by_id.get(did)
            soul = soul_by_id.get(did)
            if cand is None or soul is None:
                continue
            try:
                if soul.accept_chain(cand):
                    selected = cand
                    winner_driver_id = did
                    break
            except Exception:
                continue

        if selected is None and winner_driver_id is not None:
            selected = cand_by_id.get(winner_driver_id)

        if selected is None and candidates:
            selected = candidates[0]
            winner_driver_id = str(selected.get("driver_id") or "").strip() or None

        payload: Dict[str, Any] = {
            "type": EVENT_AUCTION_CLEARED,
            "event_type": EVENT_AUCTION_CLEARED,
            "auction_id": auction_id,
            "driver_id": (winner_driver_id or ""),
            "bid_price": selected.get("bid_price") if selected else None,
            "eta_min": selected.get("eta_min") if selected else None,
            "distance_km": selected.get("distance_km") if selected else None,
            "trace_id": trace_id,
            "strategy": resolution.get("strategy"),
            "window_seconds": resolution.get("window_seconds"),
            "timestamp_ms": int(time.time() * 1000),
        }

        try:
            await asyncio.to_thread(redis_client.publish, PUBSUB_LIVE_NEGOTIATIONS, json.dumps(payload))
        except Exception as e:
            logger.error(f"coliseum publish failed: {e}")

        fields: Dict[str, Any] = {
            "event_type": EVENT_AUCTION_CLEARED,
            "auction_id": auction_id,
            "driver_id": payload.get("driver_id") or "",
            "bid_price": payload.get("bid_price") or "",
            "payload": json.dumps(payload),
            "timestamp_ms": str(payload.get("timestamp_ms") or ""),
        }

        try:
            await asyncio.to_thread(redis_client.xadd, self.stream, fields, maxlen=10_000, approximate=True)
        except Exception as e:
            logger.error(f"coliseum stream write failed: {e}")


async def start_coliseum_loop(stop_event: asyncio.Event) -> None:
    manager = ConnectionManager()
    engine = SingularityEngine(manager=manager)
    coliseum = Coliseum(manager=manager, engine=engine)
    await coliseum.run(stop_event)

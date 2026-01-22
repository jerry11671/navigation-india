from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger

from app.chain.executor import ActionExecution, ChainExecutor
from app.chain.guardian import ChainEvent, ChainGuardian, ChainState, EdgeCase, GuardDecision
from app.core.connections import ConnectionManager
from app.core.events import EVENT_CHAIN_EVENT, STREAM_CHAIN, STREAM_RIDES, STREAM_SENSES
from app.sentinel.utils import extract_str, extract_timestamp_ms, safe_float, try_parse_json


manager = ConnectionManager()
_guardian = ChainGuardian()
_executor = ChainExecutor(manager=manager)

_STREAMS: Tuple[str, ...] = (STREAM_SENSES, STREAM_RIDES)
_STATE_TTL_SECONDS = 172800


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


def _wrap_event(stream: str, entry_id: str, fields: Any) -> Dict[str, Any]:
    event = _normalize_fields(fields)
    event.setdefault("stream", stream)
    event.setdefault("stream_entry_id", entry_id)
    event.setdefault("timestamp_ms", extract_timestamp_ms(event, fallback_ms=int(time.time() * 1000)))
    return event


def _parse_edge_case(event: Dict[str, Any]) -> Optional[EdgeCase]:
    raw = extract_str(event, "edge_case", "edgeCase", "case", "event_type", "type", "kind")
    token = str(raw or "").strip()
    if not token:
        return None

    for ec in EdgeCase:
        if ec.value.lower() == token.lower():
            return ec

    normalized = token.replace(" ", "_").replace("-", "_")
    for ec in EdgeCase:
        if ec.value.lower() == normalized.lower():
            return ec

    return None


def _merge_payload(event: Dict[str, Any]) -> Dict[str, Any]:
    data: Dict[str, Any] = dict(event)

    payload = event.get("payload")
    if isinstance(payload, dict):
        for k, v in payload.items():
            if k not in data:
                data[k] = v

    nested = event.get("data")
    if isinstance(nested, dict):
        for k, v in nested.items():
            if k not in data:
                data[k] = v

    return data


def _state_key(chain_id: str) -> str:
    return f"chain:{chain_id}:state"


def _driver_chain_index_key(driver_id: str) -> str:
    return f"driver:{driver_id}:active_chain"


def _rider_chain_index_key(rider_id: str) -> str:
    return f"rider:{rider_id}:active_chain"


def _extract_chain_id(event: Dict[str, Any]) -> Optional[str]:
    raw = extract_str(
        event,
        "chain_id",
        "chainId",
        "auction_id",
        "auctionId",
        "ride_id",
        "rideId",
        "ride_uuid",
        "rideUuid",
    )
    value = str(raw or "").strip()
    return value or None


async def _lookup_chain_id(redis_client: Any, event: Dict[str, Any]) -> Optional[str]:
    driver_id = str(extract_str(event, "driver_id") or "").strip()
    if driver_id:
        found = await asyncio.to_thread(redis_client.get, _driver_chain_index_key(driver_id))
        value = str(found or "").strip()
        if value:
            return value

    rider_id = str(extract_str(event, "rider_id", "user_id", "customer_id", "passenger_id") or "").strip()
    if rider_id:
        found = await asyncio.to_thread(redis_client.get, _rider_chain_index_key(rider_id))
        value = str(found or "").strip()
        if value:
            return value

    return None


def _state_from_hash(chain_id: str, data: Dict[str, Any]) -> Optional[ChainState]:
    driver_id = str(data.get("driver_id") or "").strip()
    if not driver_id:
        return None

    rider_a_id = str(data.get("rider_a_id") or "").strip() or None
    rider_b_id = str(data.get("rider_b_id") or "").strip() or None

    chain_value_inr = safe_float(data.get("chain_value_inr"))
    if chain_value_inr is None:
        chain_value_inr = safe_float(data.get("value_inr"))

    rider_b_tolerance_min = safe_float(data.get("rider_b_tolerance_min"))
    if rider_b_tolerance_min is None:
        rider_b_tolerance_min = safe_float(data.get("tolerance_min"))

    known = {
        "driver_id",
        "rider_a_id",
        "rider_b_id",
        "chain_value_inr",
        "value_inr",
        "rider_b_tolerance_min",
        "tolerance_min",
    }
    meta = {k: v for k, v in data.items() if k not in known}

    return ChainState(
        chain_id=str(chain_id),
        driver_id=driver_id,
        rider_a_id=rider_a_id,
        rider_b_id=rider_b_id,
        chain_value_inr=float(chain_value_inr or 0.0),
        rider_b_tolerance_min=float(rider_b_tolerance_min) if rider_b_tolerance_min is not None else None,
        meta=meta,
    )


async def _bootstrap_state(redis_client: Any, chain_id: str, event: Dict[str, Any]) -> Optional[ChainState]:
    driver_id = str(extract_str(event, "driver_id") or "").strip()
    if not driver_id:
        driver_id = str((event.get("payload") or {}).get("driver_id") or "").strip() if isinstance(event.get("payload"), dict) else ""

    if not driver_id:
        return None

    rider_a_id = str(extract_str(event, "rider_a_id", "riderAId") or "").strip() or None
    rider_b_id = str(extract_str(event, "rider_b_id", "riderBId") or "").strip() or None

    chain_value_inr = safe_float(event.get("chain_value_inr"))
    if chain_value_inr is None:
        chain_value_inr = safe_float(event.get("value_inr"))

    rider_b_tolerance_min = safe_float(event.get("rider_b_tolerance_min"))
    if rider_b_tolerance_min is None:
        rider_b_tolerance_min = safe_float(event.get("tolerance_min"))

    state = ChainState(
        chain_id=str(chain_id),
        driver_id=driver_id,
        rider_a_id=rider_a_id,
        rider_b_id=rider_b_id,
        chain_value_inr=float(chain_value_inr or 0.0),
        rider_b_tolerance_min=float(rider_b_tolerance_min) if rider_b_tolerance_min is not None else None,
        meta={},
    )

    now_ms = int(time.time() * 1000)
    mapping: Dict[str, Any] = {
        "chain_id": state.chain_id,
        "driver_id": state.driver_id,
        "rider_a_id": state.rider_a_id or "",
        "rider_b_id": state.rider_b_id or "",
        "chain_value_inr": str(state.chain_value_inr),
        "rider_b_tolerance_min": str(state.rider_b_tolerance_min or ""),
        "created_at_ms": str(now_ms),
        "updated_at_ms": str(now_ms),
        "status": "ACTIVE",
    }

    def _do() -> None:
        pipe = redis_client.pipeline()
        pipe.hset(_state_key(chain_id), mapping=mapping)
        pipe.expire(_state_key(chain_id), _STATE_TTL_SECONDS)
        pipe.setex(_driver_chain_index_key(state.driver_id), _STATE_TTL_SECONDS, state.chain_id)
        if state.rider_a_id:
            pipe.setex(_rider_chain_index_key(state.rider_a_id), _STATE_TTL_SECONDS, state.chain_id)
        if state.rider_b_id:
            pipe.setex(_rider_chain_index_key(state.rider_b_id), _STATE_TTL_SECONDS, state.chain_id)
        pipe.execute()

    await asyncio.to_thread(_do)
    return state


async def _load_state(redis_client: Any, chain_id: str) -> Optional[ChainState]:
    raw = await asyncio.to_thread(redis_client.hgetall, _state_key(chain_id))
    if not isinstance(raw, dict) or not raw:
        return None
    data: Dict[str, Any] = {}
    for k, v in raw.items():
        data[str(k)] = try_parse_json(v)
    return _state_from_hash(chain_id, data)


async def _ensure_index(redis_client: Any, state: ChainState) -> None:
    def _do() -> None:
        pipe = redis_client.pipeline()
        pipe.setex(_driver_chain_index_key(state.driver_id), _STATE_TTL_SECONDS, state.chain_id)
        if state.rider_a_id:
            pipe.setex(_rider_chain_index_key(state.rider_a_id), _STATE_TTL_SECONDS, state.chain_id)
        if state.rider_b_id:
            pipe.setex(_rider_chain_index_key(state.rider_b_id), _STATE_TTL_SECONDS, state.chain_id)
        pipe.execute()

    await asyncio.to_thread(_do)


async def _emit_chain_event(
    *,
    redis_client: Any,
    state: ChainState,
    chain_event: ChainEvent,
    source_event: Dict[str, Any],
    decision: GuardDecision,
    executions: List[ActionExecution],
) -> None:
    now_ms = int(time.time() * 1000)

    payload: Dict[str, Any] = {
        "type": EVENT_CHAIN_EVENT,
        "event_type": EVENT_CHAIN_EVENT,
        "timestamp_ms": now_ms,
        "chain_id": state.chain_id,
        "driver_id": state.driver_id,
        "rider_a_id": state.rider_a_id,
        "rider_b_id": state.rider_b_id,
        "edge_case": chain_event.type.value,
        "source_event": source_event,
        "decision": {
            "actions": [
                {"type": a.type.value, "payload": dict(a.payload or {})}
                for a in (decision.actions or [])
            ]
        },
        "executions": [
            {
                "action": {"type": r.action.type.value, "payload": dict(r.action.payload or {})},
                "ok": r.ok,
                "error": r.error,
                "meta": dict(r.meta or {}),
            }
            for r in (executions or [])
        ],
    }

    fields: Dict[str, Any] = {
        "event_type": EVENT_CHAIN_EVENT,
        "chain_id": state.chain_id,
        "driver_id": state.driver_id,
        "rider_a_id": state.rider_a_id or "",
        "rider_b_id": state.rider_b_id or "",
        "edge_case": chain_event.type.value,
        "payload": json.dumps(payload, default=str),
        "timestamp_ms": str(now_ms),
    }

    await asyncio.to_thread(redis_client.xadd, STREAM_CHAIN, fields, maxlen=10_000, approximate=True)


async def start_chain_runtime_loop(stop_event: asyncio.Event) -> None:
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

                    incoming = _wrap_event(stream_s, entry_id_s, fields)
                    edge_case = _parse_edge_case(incoming)
                    if edge_case is None:
                        continue

                    chain_id = _extract_chain_id(incoming)
                    if not chain_id:
                        chain_id = await _lookup_chain_id(redis_client, incoming)
                    if not chain_id:
                        continue

                    state = await _load_state(redis_client, chain_id)
                    if state is None:
                        state = await _bootstrap_state(redis_client, chain_id, incoming)
                    if state is None:
                        continue

                    await _ensure_index(redis_client, state)

                    chain_event = ChainEvent(type=edge_case, data=_merge_payload(incoming))
                    decision = _guardian.evaluate(state, chain_event)
                    executions: List[ActionExecution] = []
                    if decision.actions:
                        driver_state_raw = await asyncio.to_thread(redis_client.get, f"driver_state:{state.driver_id}")
                        driver_state = try_parse_json(driver_state_raw)
                        active_ride_id = None
                        if isinstance(driver_state, dict):
                            active_ride_id = str(
                                driver_state.get("active_ride_id")
                                or driver_state.get("activeRideId")
                                or ""
                            ).strip() or None

                        if active_ride_id != state.chain_id:
                            err = "reality_check_failed:no_active_ride" if not active_ride_id else "reality_check_failed:ride_mismatch"
                            logger.warning(
                                f"chain reality-check blocked actions: driver_id={state.driver_id} chain_id={state.chain_id} active_ride_id={active_ride_id} err={err}"
                            )
                            executions = [
                                ActionExecution(action=a, ok=False, error=err, meta={"active_ride_id": active_ride_id})
                                for a in decision.actions
                            ]
                        else:
                            executions = await _executor.execute(state=state, event=chain_event, decision=decision)

                    try:
                        await _emit_chain_event(
                            redis_client=redis_client,
                            state=state,
                            chain_event=chain_event,
                            source_event=incoming,
                            decision=decision,
                            executions=executions,
                        )
                    except Exception as e:
                        logger.error(f"chain runtime emit error: {e}")

        except Exception as e:
            logger.error(f"chain runtime loop error: {e}")
            await asyncio.sleep(0.5)

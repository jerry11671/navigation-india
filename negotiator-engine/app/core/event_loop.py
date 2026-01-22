"""Nexus Package"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from decimal import Decimal
from typing import Any, Dict, Optional

from loguru import logger

from app.agents.base import AgentResponse, RequestType, RideContext
from app.agents.compliance_agent import ComplianceAgent
from app.agents.director_agent import DirectorAgent
from app.agents.finance_agent import FinanceAgent
from app.agents.growth_agent import GrowthAgent
from app.agents.intel_agent import IntelAgent
from app.core.connections import ConnectionManager
from app.core.context import shadow_mode_var
from app.core.config import settings
from app.core.database import fetch_vehicle_matrix_async, upsert_log_async


manager = ConnectionManager()


def _safe_float(value: Any) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def _safe_request_type(value: Any) -> RequestType:
    raw = str(value or "").strip().upper() or "QUOTE"
    try:
        return RequestType(raw)
    except Exception:
        return RequestType.QUOTE


def _safe_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)
    except Exception:
        return None


def _build_context(inputs: Dict[str, Any], trace_id: str, *, is_shadow: bool) -> RideContext:
    server_now_ms = int(time.time() * 1000)
    grace_buffer_ms = 5000

    booking_created_at_ms = _safe_int(inputs.get("booking_created_at_ms"))
    if booking_created_at_ms is None:
        booking_created_at_ms = _safe_int(inputs.get("booking_timestamp_ms"))
    if booking_created_at_ms is None:
        booking_created_at_ms = _safe_int(inputs.get("booking_time_ms"))

    duration_held_ms: Optional[int] = None
    if booking_created_at_ms is not None:
        raw = server_now_ms - int(booking_created_at_ms) - grace_buffer_ms
        duration_held_ms = raw if raw > 0 else 0

    surge_multiplier = inputs.get("surge_multiplier")
    if surge_multiplier is None:
        surge_multiplier_value = 1.0
    else:
        surge_multiplier_value = _safe_float(surge_multiplier)
        if surge_multiplier_value <= 0:
            surge_multiplier_value = 1.0

    negotiation_round = _safe_int(inputs.get("negotiation_round"))
    if negotiation_round is None or negotiation_round < 1:
        negotiation_round = 1

    return RideContext(
        trace_id=trace_id,
        city_id=str(inputs.get("city_id") or "GLOBAL").strip() or "GLOBAL",
        vehicle_type=str(inputs.get("vehicle_type") or inputs.get("vehicle_code") or "").strip().lower() or "auto",
        request_type=_safe_request_type(inputs.get("request_type") or inputs.get("event_type")),
        booking_created_at_ms=booking_created_at_ms,
        booking_timestamp_ms=_safe_int(inputs.get("booking_timestamp_ms")) or _safe_int(inputs.get("booking_time_ms")),
        duration_held_ms=duration_held_ms,
        cancellation_reason=(str(inputs.get("cancellation_reason") or "").strip() or None),
        customer_bid=_safe_float(inputs.get("customer_bid")),
        driver_floor=_safe_float(inputs.get("driver_floor")),
        driver_ceiling=_safe_float(inputs.get("driver_ceiling")),
        surge_multiplier=surge_multiplier_value,
        negotiation_round=int(negotiation_round),
        distance_km=_safe_float(inputs.get("distance_km") if "distance_km" in inputs else inputs.get("dist_km")),
        duration_min=_safe_float(inputs.get("duration_min") if "duration_min" in inputs else inputs.get("time_min")),
        walking_distance_m=_safe_float(inputs.get("walking_distance_m") if "walking_distance_m" in inputs else inputs.get("walking_distance")),
        driver_sub_tier=str(inputs.get("driver_sub_tier") or "BASIC").strip().upper() or "BASIC",
        is_night_time=bool(inputs.get("is_night_time") or inputs.get("is_night") or False),
        is_shadow_mode=bool(is_shadow),
    )


async def _run_agent(agent, context: RideContext) -> AgentResponse:
    timeout_s = settings.AGENT_TIMEOUT_MS / 1000.0
    session = await manager.get_db_session()
    async with session:
        try:
            return await asyncio.wait_for(agent.safe_run(context, session), timeout=timeout_s)
        except asyncio.TimeoutError:
            return AgentResponse(
                agent_name=getattr(agent, "agent_name", agent.__class__.__name__),
                reasoning="neutral_on_timeout",
                metadata={"timeout_ms": settings.AGENT_TIMEOUT_MS},
            )


async def process_request(payload: Dict[str, Any], *, is_shadow: bool) -> Dict[str, Any]:
    trace_id = str(payload.get("trace_id") or "").strip() or uuid.uuid4().hex[:16]
    inputs = payload.get("inputs") or {}
    inputs = dict(inputs)
    inputs.setdefault("trace_id", trace_id)

    token = shadow_mode_var.set(bool(is_shadow))
    try:
        context = _build_context(inputs, trace_id, is_shadow=is_shadow)

        intel = IntelAgent()
        compliance = ComplianceAgent()
        growth = GrowthAgent()
        finance = FinanceAgent()

        results = await asyncio.gather(
            _run_agent(intel, context),
            _run_agent(compliance, context),
            _run_agent(growth, context),
            _run_agent(finance, context),
            return_exceptions=True,
        )

        votes: Dict[str, AgentResponse] = {}
        for resp in results:
            if isinstance(resp, Exception):
                continue
            votes[resp.agent_name] = resp

        director = DirectorAgent()
        final = await director.resolve(context, votes)

        vehicle_code = (context.vehicle_type or "").strip().lower()
        confirmed_time = bool(inputs.get("confirmed_time"))

        matrix = None
        try:
            session = await manager.get_db_session()
            async with session:
                matrix = await fetch_vehicle_matrix_async(session, vehicle_code)
        except Exception:
            matrix = None

        pricing_model = str((matrix or {}).get("pricing_model") or "DISTANCE_TIME").upper()
        base_fare = _safe_float((matrix or {}).get("base_fare"))
        per_km = _safe_float((matrix or {}).get("per_km_rate"))
        per_min = _safe_float((matrix or {}).get("per_minute_rate"))
        min_shift_hours = _safe_float((matrix or {}).get("min_shift_hours"))
        if min_shift_hours <= 0:
            min_shift_hours = 1.0

        dist = max(float(context.distance_km or 0.0), 0.0)
        minutes = max(float(context.duration_min or 0.0), 0.0)

        billed_hours: Optional[float] = None
        hourly_rate: Optional[float] = None
        proposed_fare: float

        if pricing_model == "HOURLY":
            hourly_rate = base_fare + (60.0 * per_min)
            if confirmed_time:
                raw_hours = (minutes / 60.0) if minutes > 0 else 0.0
                billed_hours = max(raw_hours, min_shift_hours)
                proposed_fare = hourly_rate * billed_hours
            else:
                proposed_fare = 0.0
        else:
            proposed_fare = base_fare + (dist * per_km) + (minutes * per_min)

        safety_fee = 5.0
        insurance_fee = 1.0

        gst_percent = 5.0
        try:
            gst_percent = float((matrix or {}).get("gst_percent") or gst_percent)
        except Exception:
            gst_percent = gst_percent

        final_price = float(final.suggested_price or 0.0)

        if context.request_type == RequestType.CANCEL:
            pricing_model = "CANCELLATION"
            pre_tax = max(float(final_price) / 1.18, 0.0) if final_price > 0 else 0.0
            safety_fee = 0.0
            insurance_fee = 0.0
            gst_percent = 18.0
            gst_amount = pre_tax * (gst_percent / 100.0)
            final_price = pre_tax + gst_amount
        elif context.request_type == RequestType.NO_SHOW:
            pricing_model = "NO_SHOW"
            pre_tax = max(float(final_price), 0.0)
            safety_fee = 0.0
            insurance_fee = 0.0
            gst_percent = 0.0
            gst_amount = 0.0
            final_price = pre_tax
        else:
            if pricing_model == "HOURLY" and not confirmed_time:
                pre_tax = 0.0
            else:
                pre_tax = proposed_fare

            if context.is_night_time and pre_tax > 0:
                pre_tax = pre_tax * float(settings.NIGHT_MULTIPLIER)

            gst_amount = (pre_tax + safety_fee + insurance_fee) * (gst_percent / 100.0)

        commission_percent = 10.0
        if context.driver_sub_tier == "GOLD":
            commission_percent = 0.0
        elif context.driver_sub_tier == "BASIC":
            commission_percent = 15.0

        commission_amount = float((Decimal(str(final_price)) * Decimal(str(commission_percent)) / Decimal("100")).quantize(Decimal("0.01")))

        verdict = {
            "trace_id": trace_id,
            "votes": {k: v.model_dump() for k, v in votes.items()},
            "final": {
                "trace": {
                    "source": "NEXUS",
                    "shadow": bool(is_shadow),
                },
                "vehicle": {
                    "vehicle_type": context.vehicle_type,
                    "pricing_model": pricing_model,
                    "hourly_rate": hourly_rate,
                    "billed_hours": billed_hours,
                    "confirmed_time": bool(confirmed_time),
                    "min_shift_hours": min_shift_hours,
                    "proposed_fare": proposed_fare,
                },
                "pricing": {
                    "base_fare": pre_tax,
                    "safety_fee": safety_fee,
                    "insurance_fee": insurance_fee,
                    "gst_percent": gst_percent,
                    "gst_amount": gst_amount,
                    "total": final_price,
                },
                "finance": {
                    "commission_percent": commission_percent,
                    "commission_amount": commission_amount,
                },
                "ui_alert": (final.metadata or {}).get("ui_alert"),
                "director": final.model_dump(),
            },
        }

        try:
            session = await manager.get_db_session()
            async with session:
                await upsert_log_async(session, trace_id, inputs, verdict["votes"], verdict["final"])
        except Exception as e:
            logger.error(f"nexus persist error: {e}")

        try:
            redis_client = manager.get_redis_client()
            channel = f"{manager.verdict_prefix()}:{trace_id}"

            await asyncio.to_thread(redis_client.publish, channel, json.dumps(verdict))
            try:
                await asyncio.to_thread(redis_client.setex, f"{channel}:CACHE", 60, json.dumps(verdict))
            except Exception:
                pass
        except Exception as e:
            logger.error(f"nexus publish error: {e}")

        return verdict
    finally:
        shadow_mode_var.reset(token)


async def start_nexus_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            redis_client = manager.get_redis_client()

            token_main = shadow_mode_var.set(False)
            try:
                item = await asyncio.to_thread(redis_client.brpop, manager.inbox_key(), 1)
            finally:
                shadow_mode_var.reset(token_main)

            if item:
                _, message_json = item
                try:
                    payload = json.loads(message_json)
                except Exception:
                    continue
                await process_request(payload, is_shadow=False)
                continue

            token_shadow = shadow_mode_var.set(True)
            try:
                item_shadow = await asyncio.to_thread(redis_client.brpop, manager.inbox_key(), 1)
            finally:
                shadow_mode_var.reset(token_shadow)

            if not item_shadow:
                continue

            _, message_json = item_shadow
            try:
                payload = json.loads(message_json)
            except Exception:
                continue
            await process_request(payload, is_shadow=True)
        except Exception as e:
            logger.error(f"nexus loop error: {e}")
            await asyncio.sleep(0.5)

from __future__ import annotations

import asyncio
from decimal import Decimal
from typing import Any, Dict, Optional

from app.core.database import fetch_signal, get_vehicle_matrix


def _d(value: Any) -> Decimal:
    if value is None:
        return Decimal("0")
    return Decimal(str(value))


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


def _compute_proposed_from_matrix(inputs: Dict[str, Any]) -> Dict[str, Any]:
    vehicle_code = str(inputs.get("vehicle_code") or "").strip().lower()
    matrix = get_vehicle_matrix(vehicle_code) if vehicle_code else None

    dist_km = _d(inputs.get("dist_km"))
    time_min = _d(inputs.get("time_min"))
    confirmed_time = bool(inputs.get("confirmed_time"))

    pricing_model = str((matrix or {}).get("pricing_model") or "DISTANCE_TIME").upper()
    base_fare = _d((matrix or {}).get("base_fare"))
    per_km_rate = _d((matrix or {}).get("per_km_rate"))
    per_minute_rate = _d((matrix or {}).get("per_minute_rate"))

    min_shift_hours = _d((matrix or {}).get("min_shift_hours"))
    if min_shift_hours <= 0:
        min_shift_hours = Decimal("1")

    billed_hours: Optional[Decimal] = None
    hourly_rate: Optional[Decimal] = None
    proposed: Decimal

    if pricing_model == "HOURLY":
        hourly_rate = base_fare + (Decimal("60") * per_minute_rate)
        if confirmed_time:
            raw_hours = (time_min / Decimal("60")) if time_min > 0 else Decimal("0")
            billed_hours = raw_hours if raw_hours >= min_shift_hours else min_shift_hours
            proposed = hourly_rate * billed_hours
        else:
            proposed = Decimal("0")
    else:
        proposed = base_fare + (dist_km * per_km_rate) + (time_min * per_minute_rate)

    return {
        "matrix": matrix,
        "pricing_model": pricing_model,
        "base_fare": base_fare,
        "per_km_rate": per_km_rate,
        "per_minute_rate": per_minute_rate,
        "min_shift_hours": min_shift_hours,
        "billed_hours": billed_hours,
        "hourly_rate": hourly_rate,
        "proposed_fare": _money(proposed),
    }


async def intel_agent(inputs: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        competitor = await asyncio.to_thread(fetch_signal, "competitor")
        fuel = await asyncio.to_thread(fetch_signal, "fuel")
        if competitor is None and fuel is None:
            return None
        return {"competitor": competitor, "fuel": fuel}
    except Exception:
        return None


async def compliance_agent(inputs: Dict[str, Any]) -> Dict[str, Any]:
    proposed = _d(inputs.get("proposed_fare"))
    reference = _d(inputs.get("reference_fare"))
    if reference <= 0:
        reference = proposed
        if reference <= 0:
            return {"status": "PASS", "reason": "missing_reference"}

    low = reference * Decimal("0.5")
    high = reference * Decimal("2.0")

    if proposed < low:
        return {
            "status": "VETO",
            "reason": "below_mvag_band",
            "clamped_fare": float(low),
            "band": {"min": float(low), "max": float(high)},
        }

    if proposed > high:
        return {
            "status": "VETO",
            "reason": "above_mvag_band",
            "clamped_fare": float(high),
            "band": {"min": float(low), "max": float(high)},
        }

    return {"status": "PASS", "band": {"min": float(low), "max": float(high)}}


async def growth_agent(inputs: Dict[str, Any]) -> Dict[str, Any]:
    proposed = _d(inputs.get("proposed_fare"))
    share = inputs.get("market_share")
    is_bulk = bool(inputs.get("bulk"))
    vehicle_code = str(inputs.get("vehicle_code") or "").strip().lower()

    if share is None:
        return {"status": "NOOP", "reason": "missing_market_share"}

    try:
        share_value = Decimal(str(share))
    except Exception:
        return {"status": "NOOP", "reason": "invalid_market_share"}

    if share_value >= Decimal("0.5"):
        return {"status": "NOOP", "reason": "share_ok"}

    multiplier = Decimal("0.85")
    if vehicle_code == "jcb" and is_bulk:
        multiplier = multiplier * Decimal("0.90")

    adjusted = proposed * multiplier
    return {
        "status": "ADJUST",
        "reason": "undercut_to_gain_share",
        "multiplier": float(multiplier),
        "adjusted_fare": float(adjusted),
    }


async def finance_agent(inputs: Dict[str, Any]) -> Dict[str, Any]:
    plan = str(inputs.get("driver_subscription") or "").strip().lower()

    safety_fee = Decimal("0")
    insurance_fee = Decimal("0")

    try:
        sig = await asyncio.to_thread(fetch_signal, "fees")
        if isinstance(sig, dict):
            safety_fee = _d(sig.get("safety_fee"))
            insurance_fee = _d(sig.get("insurance_fee"))
    except Exception:
        pass

    commission_percent = Decimal("10")
    if plan == "gold":
        commission_percent = Decimal("0")

    return {
        "status": "OK",
        "commission_percent": float(commission_percent),
        "fees": {
            "safety_fee": float(safety_fee),
            "insurance_fee": float(insurance_fee),
        },
    }


async def director_agent(inputs: Dict[str, Any], votes: Dict[str, Any]) -> Dict[str, Any]:
    vehicle_code = str(inputs.get("vehicle_code") or "").strip().lower()
    computed = await asyncio.to_thread(_compute_proposed_from_matrix, inputs)
    matrix = computed.get("matrix")

    gst_percent = _d((matrix or {}).get("gst_percent")) if matrix else Decimal("0")

    proposed = _d(inputs.get("proposed_fare"))
    if proposed <= 0:
        proposed = _d(computed.get("proposed_fare"))

    reference = _d(inputs.get("reference_fare"))
    if reference <= 0:
        reference = proposed

    compliance = votes.get("COMPLIANCE") or {}
    if compliance.get("status") == "VETO":
        base = _d(compliance.get("clamped_fare"))
        reason = compliance.get("reason")
        source = "COMPLIANCE"
    else:
        source = "DIRECTOR"
        reason = "ok"
        base = proposed

        growth = votes.get("GROWTH") or {}
        if growth.get("status") == "ADJUST":
            base = _d(growth.get("adjusted_fare"))
            source = "GROWTH"
            reason = growth.get("reason")

    finance = votes.get("FINANCE") or {}
    fees = finance.get("fees") or {}
    safety_fee = _d(fees.get("safety_fee"))
    insurance_fee = _d(fees.get("insurance_fee"))

    subtotal = base + safety_fee + insurance_fee
    gst_amount = (subtotal * gst_percent / Decimal("100")) if subtotal > 0 else Decimal("0")
    total = subtotal + gst_amount

    pricing_model = str(computed.get("pricing_model") or "DISTANCE_TIME").upper()
    hourly_rate = computed.get("hourly_rate")
    billed_hours = computed.get("billed_hours")
    min_shift_hours = computed.get("min_shift_hours")

    return {
        "trace": {
            "source": source,
            "reason": reason,
        },
        "vehicle": {
            "vehicle_code": vehicle_code,
            "pricing_model": pricing_model,
            "min_shift_hours": float(min_shift_hours) if min_shift_hours is not None else None,
            "hourly_rate": float(_money(_d(hourly_rate))) if hourly_rate is not None else None,
            "billed_hours": float(_d(billed_hours)) if billed_hours is not None else None,
            "reference_fare": float(_money(reference)) if reference > 0 else None,
            "proposed_fare": float(_money(proposed)) if proposed > 0 else None,
        },
        "pricing": {
            "base_fare": float(base),
            "safety_fee": float(safety_fee),
            "insurance_fee": float(insurance_fee),
            "gst_percent": float(gst_percent),
            "gst_amount": float(gst_amount),
            "total": float(total),
        },
        "finance": {
            "commission_percent": float(_d(finance.get("commission_percent"))),
            "plan": inputs.get("driver_subscription"),
        },
    }

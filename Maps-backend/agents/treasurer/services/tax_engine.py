from __future__ import annotations

import asyncio
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

import httpx

from shared.runtime_config import build_internal_services


_TWO_PLACES = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def _normalize_plan(value: Any) -> str:
    if value is None:
        return ""
    if hasattr(value, "value"):
        try:
            return str(getattr(value, "value") or "").strip().lower()
        except Exception:
            pass
    return str(value).strip().lower()


def _safe_internal_status() -> Dict[str, Any]:
    return {"plan": "free", "is_valid": False}


async def fetch_internal_status(user_id: str) -> Dict[str, Any]:
    user = str(user_id or "").strip()
    if not user:
        return _safe_internal_status()

    base_url = (build_internal_services().get("subscription") or "").rstrip("/")
    if not base_url:
        return _safe_internal_status()

    url = f"{base_url}/internal/status/{user}"
    try:
        async with httpx.AsyncClient(timeout=0.6) as client:
            resp = await client.get(url)

        if resp.status_code != 200:
            return _safe_internal_status()

        data = resp.json()
        plan = str(data.get("plan") or "free")
        is_valid = bool(data.get("is_valid") or False)
        return {"plan": plan, "is_valid": is_valid}
    except Exception:
        return _safe_internal_status()


def fetch_internal_status_sync(user_id: str) -> Dict[str, Any]:
    user = str(user_id or "").strip()
    if not user:
        return _safe_internal_status()

    base_url = (build_internal_services().get("subscription") or "").rstrip("/")
    if not base_url:
        return _safe_internal_status()

    url = f"{base_url}/internal/status/{user}"
    try:
        with httpx.Client(timeout=0.6) as client:
            resp = client.get(url)

        if resp.status_code != 200:
            return _safe_internal_status()

        data = resp.json()
        plan = str(data.get("plan") or "free")
        is_valid = bool(data.get("is_valid") or False)
        return {"plan": plan, "is_valid": is_valid}
    except Exception:
        return _safe_internal_status()


def calculate_split(
    market_price: float,
    driver_plan: str,
    passenger_plan: str,
    base_price: Optional[float] = None,
) -> Dict[str, float]:
    market = Decimal(str(market_price or 0))
    base_reference = Decimal(str(base_price if base_price is not None else market_price or 0))

    driver_plan_norm = _normalize_plan(driver_plan)
    passenger_plan_norm = _normalize_plan(passenger_plan)

    if passenger_plan_norm in {"premium", "titanium", "elite"}:
        effective_price = min(market, _money(base_reference * Decimal("1.10")))
    else:
        effective_price = market

    base_fare = effective_price / Decimal("1.05")
    gst_payable = effective_price - base_fare

    commission = Decimal("0")
    platform_fee = Decimal("0")
    if driver_plan_norm in {"titanium", "elite", "gold"}:
        platform_fee = Decimal("20.0")
    else:
        commission = base_fare * Decimal("0.20")

    driver_net = base_fare - commission - platform_fee

    gst_out = _money(gst_payable)
    navigate_rev = _money(commission + platform_fee)
    driver_out = _money(driver_net)

    return {
        "gst": float(gst_out),
        "navigate_revenue": float(navigate_rev),
        "driver_payout": float(driver_out),
    }


async def calculate_split_for_users(
    market_price: float,
    driver_id: str,
    passenger_id: str,
    base_price: Optional[float] = None,
) -> Dict[str, float]:
    driver_status, passenger_status = await asyncio.gather(
        fetch_internal_status(driver_id),
        fetch_internal_status(passenger_id),
    )

    driver_valid = bool(driver_status.get("is_valid") or False)
    passenger_valid = bool(passenger_status.get("is_valid") or False)

    driver_plan = str(driver_status.get("plan") or "free") if driver_valid else "free"
    passenger_plan = str(passenger_status.get("plan") or "free") if passenger_valid else "free"

    return calculate_split(
        market_price=market_price,
        driver_plan=driver_plan,
        passenger_plan=passenger_plan,
        base_price=base_price,
    )


def calculate_split_for_users_sync(
    market_price: float,
    driver_id: str,
    passenger_id: str,
    base_price: Optional[float] = None,
) -> Dict[str, float]:
    driver_status = fetch_internal_status_sync(driver_id)
    passenger_status = fetch_internal_status_sync(passenger_id)

    driver_valid = bool(driver_status.get("is_valid") or False)
    passenger_valid = bool(passenger_status.get("is_valid") or False)

    driver_plan = str(driver_status.get("plan") or "free") if driver_valid else "free"
    passenger_plan = str(passenger_status.get("plan") or "free") if passenger_valid else "free"

    return calculate_split(
        market_price=market_price,
        driver_plan=driver_plan,
        passenger_plan=passenger_plan,
        base_price=base_price,
    )

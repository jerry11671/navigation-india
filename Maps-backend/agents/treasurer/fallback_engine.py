from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

from agents.treasurer.models import FareEstimate, FareFinance, FarePricing, FareTrace, FareVehicle


@dataclass(frozen=True)
class FareContext:
    trace_id: str
    vehicle_type: str
    dist_km: float
    time_min: float
    driver_sub: str
    is_shadow: bool = False
    confirmed_time: bool = False

    request_type: str = "QUOTE"
    booking_timestamp_ms: Optional[int] = None
    cancellation_reason: Optional[str] = None


class SmartFallbackCalculator:
    FIXED_SAFETY_FEE = Decimal("5")
    FIXED_INSURANCE_FEE = Decimal("0")

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self._config = config if config is not None else self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        inline = (os.getenv("NEXUS_FALLBACK_CONFIG") or "").strip()
        if inline:
            return json.loads(inline)

        config_path = (os.getenv("NEXUS_FALLBACK_CONFIG_PATH") or "").strip()
        if not config_path:
            config_path = os.path.join(os.path.dirname(__file__), "fallback_config.json")

        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _d(self, v: Any) -> Decimal:
        if v is None:
            return Decimal("0")
        return Decimal(str(v))

    def _money(self, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def calculate(self, ctx: FareContext) -> FareEstimate:
        vehicle = (ctx.vehicle_type or "").strip().lower() or "auto"
        request_type = (ctx.request_type or "QUOTE").strip().upper() or "QUOTE"

        if request_type == "CANCEL" and vehicle in {"mini_bus", "bus_ac"} and ctx.booking_timestamp_ms is not None:
            try:
                now_ms = int(time.time() * 1000)
                held_seconds = max((now_ms - int(ctx.booking_timestamp_ms)) / 1000.0, 0.0)
            except Exception:
                held_seconds = 0.0

            if held_seconds > 120.0:
                cfg = (self._config or {}).get(vehicle) or {}
                static_base = self._d(cfg.get("base") or 0)

                penalty_base = static_base * Decimal("0.10")
                gst_percent = Decimal("18")
                gst_amount = penalty_base * (gst_percent / Decimal("100"))
                total = penalty_base + gst_amount

                return FareEstimate(
                    trace_id=str(ctx.trace_id),
                    trace=FareTrace(source="fallback", shadow=bool(ctx.is_shadow), reason="cancellation_fallback"),
                    vehicle=FareVehicle(
                        vehicle_type=vehicle,
                        pricing_model="CANCELLATION",
                        hourly_rate=None,
                        billed_hours=None,
                        confirmed_time=False,
                        min_shift_hours=None,
                        proposed_fare=float(self._money(penalty_base)),
                    ),
                    pricing=FarePricing(
                        base_fare=float(self._money(penalty_base)),
                        safety_fee=0.0,
                        insurance_fee=0.0,
                        gst_percent=float(gst_percent),
                        gst_amount=float(self._money(gst_amount)),
                        total=float(self._money(total)),
                    ),
                    finance=FareFinance(
                        commission_percent=0.0,
                        commission_amount=0.0,
                    ),
                    raw=None,
                )
        dist = self._d(ctx.dist_km)
        minutes = self._d(ctx.time_min)

        cfg = (self._config or {}).get(vehicle) or {}

        pricing_model = "DISTANCE_TIME"
        base_fare = Decimal("0")

        hourly_rate: Optional[Decimal] = None
        billed_hours: Optional[Decimal] = None
        min_shift_hours: Optional[Decimal] = None

        if "hourly" in cfg:
            pricing_model = "HOURLY"
            hourly_rate = self._d(cfg.get("hourly"))
            min_shift_hours = self._d(cfg.get("min_shift_hours") or 1)

            if ctx.confirmed_time:
                raw_hours = (minutes / Decimal("60")) if minutes > 0 else Decimal("0")
                billed_hours = raw_hours if raw_hours >= min_shift_hours else min_shift_hours
                base_fare = hourly_rate * billed_hours
            else:
                base_fare = Decimal("0")
        else:
            base = self._d(cfg.get("base") or 0)
            per_km = self._d(cfg.get("per_km") or 0)
            per_min = self._d(cfg.get("per_min") or 0)
            base_fare = base + (dist * per_km) + (minutes * per_min)

        vehicle_is_jcb = vehicle == "jcb"
        gst_percent = Decimal("18") if vehicle_is_jcb else Decimal("5")

        if pricing_model == "HOURLY" and not ctx.confirmed_time:
            safety_fee = Decimal("0")
            insurance_fee = Decimal("0")
        else:
            safety_fee = self.FIXED_SAFETY_FEE
            insurance_fee = self.FIXED_INSURANCE_FEE

        gst_amount = base_fare * (gst_percent / Decimal("100"))
        total = base_fare + safety_fee + insurance_fee + gst_amount

        commission_percent = Decimal("0") if (ctx.driver_sub or "").strip().upper() == "GOLD" else Decimal("15")
        commission_amount = total * (commission_percent / Decimal("100"))

        return FareEstimate(
            trace_id=str(ctx.trace_id),
            trace=FareTrace(source="fallback", shadow=bool(ctx.is_shadow), reason="smart_fallback"),
            vehicle=FareVehicle(
                vehicle_type=vehicle,
                pricing_model=pricing_model,
                hourly_rate=float(self._money(hourly_rate)) if hourly_rate is not None else None,
                billed_hours=float(billed_hours) if billed_hours is not None else None,
                confirmed_time=bool(ctx.confirmed_time),
                min_shift_hours=float(min_shift_hours) if min_shift_hours is not None else None,
                proposed_fare=float(self._money(base_fare)),
            ),
            pricing=FarePricing(
                base_fare=float(self._money(base_fare)),
                safety_fee=float(self._money(safety_fee)),
                insurance_fee=float(self._money(insurance_fee)),
                gst_percent=float(gst_percent),
                gst_amount=float(self._money(gst_amount)),
                total=float(self._money(total)),
            ),
            finance=FareFinance(
                commission_percent=float(commission_percent),
                commission_amount=float(self._money(commission_amount)),
            ),
            raw=None,
        )

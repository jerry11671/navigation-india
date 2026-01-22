"""Nexus Package"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentResponse, BaseAgent, RideContext
from app.core.config import settings
from app.core.database import fetch_vehicle_matrix_async


class FinanceAgent(BaseAgent):
    agent_name = "finance"

    def _commission_percent(self, tier: str) -> float:
        tier = (tier or "BASIC").strip().upper()
        if tier == "GOLD":
            return 0.0
        if tier == "SILVER":
            return 10.0
        return 15.0

    def _default_gst(self, vehicle_type: str) -> float:
        vt = (vehicle_type or "").strip().lower()
        if vt in {"jcb", "crane"}:
            return 18.0
        return 5.0

    async def run(self, context: RideContext, db_session: AsyncSession) -> AgentResponse:
        walking_m = max(float(context.walking_distance_m or 0.0), 0.0)
        if bool(context.is_night_time) and walking_m > float(settings.NIGHT_WALKING_VETO_MIN_METERS):
            return AgentResponse(
                agent_name=self.agent_name,
                reasoning="safety_veto_walking_at_night",
                metadata={
                    "veto": True,
                    "walking_distance_m": walking_m,
                    "night_walking_veto_min_m": float(settings.NIGHT_WALKING_VETO_MIN_METERS),
                },
            )

        vehicle_code = (context.vehicle_type or "").strip().lower()
        matrix = await fetch_vehicle_matrix_async(db_session, vehicle_code)

        base_fare = float(matrix.get("base_fare") or 0) if matrix else 0.0
        per_km = float(matrix.get("per_km_rate") or 0) if matrix else 0.0
        per_min = float(matrix.get("per_minute_rate") or 0) if matrix else 0.0
        pricing_model = str((matrix or {}).get("pricing_model") or "DISTANCE_TIME").upper()
        min_shift_hours = float(matrix.get("min_shift_hours") or 1) if matrix else 1.0

        dist = max(float(context.distance_km or 0.0), 0.0)
        minutes = max(float(context.duration_min or 0.0), 0.0)

        pre_tax_cost = 0.0
        billed_hours: Optional[float] = None
        hourly_rate: Optional[float] = None

        if pricing_model == "HOURLY":
            hourly_rate = base_fare + (60.0 * per_min)
            raw_hours = (minutes / 60.0) if minutes > 0 else 0.0
            billed_hours = max(raw_hours, min_shift_hours if min_shift_hours > 0 else 1.0)
            pre_tax_cost = hourly_rate * billed_hours
        else:
            pre_tax_cost = base_fare + (dist * per_km) + (minutes * per_min)

        safety_fee = 5.0
        insurance_levy = 1.0

        gst_percent = self._default_gst(context.vehicle_type)
        if matrix and matrix.get("gst_percent") is not None:
            try:
                gst_percent = float(matrix.get("gst_percent"))
            except Exception:
                gst_percent = gst_percent

        gst_amount = (pre_tax_cost + safety_fee + insurance_levy) * (gst_percent / 100.0)
        total_cost = pre_tax_cost + safety_fee + insurance_levy + gst_amount

        commission_percent = self._commission_percent(context.driver_sub_tier)
        denom = 1.0 - (commission_percent / 100.0)
        if denom <= 0:
            return AgentResponse(
                agent_name=self.agent_name,
                reasoning="invalid_commission",
                metadata={"commission_percent": commission_percent},
            )

        breakeven = total_cost / denom

        walking_discount_amount = 0.0
        if walking_m > float(settings.WALKING_DISCOUNT_MIN_METERS):
            walking_discount_amount = float(settings.WALKING_DISCOUNT_AMOUNT)

        return AgentResponse(
            agent_name=self.agent_name,
            price_floor=float(breakeven),
            reasoning="breakeven_floor",
            metadata={
                "pre_tax_cost": pre_tax_cost,
                "safety_fee": safety_fee,
                "insurance_levy": insurance_levy,
                "gst_percent": gst_percent,
                "gst_amount": gst_amount,
                "commission_percent": commission_percent,
                "pricing_model": pricing_model,
                "hourly_rate": hourly_rate,
                "billed_hours": billed_hours,
                "walking_distance_m": walking_m,
                "walking_discount_amount": walking_discount_amount,
            },
        )

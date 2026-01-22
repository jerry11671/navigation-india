"""Nexus Package"""

from __future__ import annotations

import time
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentResponse, BaseAgent, RequestType, RideContext
from app.core.config import settings
from app.core.database import fetch_market_metric_async, fetch_market_signal_async, fetch_vehicle_matrix_async, is_stale


class GrowthAgent(BaseAgent):
    agent_name = "growth"

    async def run(self, context: RideContext, db_session: AsyncSession) -> AgentResponse:
        held_seconds = 0.0
        if context.duration_held_ms is not None:
            try:
                held_seconds = max(float(context.duration_held_ms) / 1000.0, 0.0)
            except Exception:
                held_seconds = 0.0
        elif context.booking_timestamp_ms is not None:
            try:
                now_ms = int(time.time() * 1000)
                held_seconds = max((now_ms - int(context.booking_timestamp_ms)) / 1000.0, 0.0)
            except Exception:
                held_seconds = 0.0

        vehicle_lower = (context.vehicle_type or "").strip().lower()

        if (
            context.request_type == RequestType.QUOTE
            and context.customer_bid is not None
            and (context.driver_floor is not None or context.driver_ceiling is not None)
        ):
            matrix = await fetch_vehicle_matrix_async(db_session, vehicle_lower)
            system_base_fare = 0.0
            if matrix and matrix.get("base_fare") is not None:
                try:
                    system_base_fare = float(matrix.get("base_fare") or 0.0)
                except Exception:
                    system_base_fare = 0.0

            driver_floor = float(context.driver_floor or 0.0)
            driver_ceiling = float(context.driver_ceiling) if context.driver_ceiling is not None else None
            surge = float(context.surge_multiplier or 1.0)
            if surge <= 0:
                surge = 1.0

            effective_floor = max(driver_floor, system_base_fare * surge)
            customer_bid = float(context.customer_bid or 0.0)

            if driver_ceiling is not None and customer_bid > (driver_ceiling * 1.5):
                return AgentResponse(
                    agent_name=self.agent_name,
                    suggested_price=float(driver_ceiling),
                    reasoning="WARNING_HIGHBALL",
                    metadata={
                        "customer_bid": customer_bid,
                        "driver_ceiling": driver_ceiling,
                        "effective_floor": effective_floor,
                        "system_base_fare": system_base_fare,
                        "surge_multiplier": surge,
                        "negotiation_round": int(context.negotiation_round or 1),
                    },
                )

            if int(context.negotiation_round or 1) > 3:
                final_offer = int(round(float(effective_floor) / 10.0) * 10)
                return AgentResponse(
                    agent_name=self.agent_name,
                    suggested_price=float(final_offer),
                    reasoning="FINAL_OFFER",
                    metadata={
                        "effective_floor": effective_floor,
                        "system_base_fare": system_base_fare,
                        "surge_multiplier": surge,
                        "negotiation_round": int(context.negotiation_round or 1),
                    },
                )

            if customer_bid >= effective_floor:
                accepted = int(round(float(customer_bid) / 10.0) * 10)
                return AgentResponse(
                    agent_name=self.agent_name,
                    suggested_price=float(accepted),
                    reasoning="ACCEPT",
                    metadata={
                        "customer_bid": customer_bid,
                        "effective_floor": effective_floor,
                        "system_base_fare": system_base_fare,
                        "surge_multiplier": surge,
                        "negotiation_round": int(context.negotiation_round or 1),
                    },
                )

            counter_offer = int(round(float(effective_floor) / 10.0) * 10)
            return AgentResponse(
                agent_name=self.agent_name,
                suggested_price=float(counter_offer),
                reasoning="COUNTER",
                metadata={
                    "customer_bid": customer_bid,
                    "effective_floor": effective_floor,
                    "system_base_fare": system_base_fare,
                    "surge_multiplier": surge,
                    "negotiation_round": int(context.negotiation_round or 1),
                },
            )

        if context.request_type == RequestType.CANCEL:
            if vehicle_lower in {"mini_bus", "bus_ac"} and held_seconds > 120.0:
                matrix = await fetch_vehicle_matrix_async(db_session, vehicle_lower)
                base_fare = 0.0
                if matrix and matrix.get("base_fare") is not None:
                    try:
                        base_fare = float(matrix.get("base_fare") or 0.0)
                    except Exception:
                        base_fare = 0.0

                penalty_base = base_fare * 0.10
                tax = penalty_base * 0.18
                total = penalty_base + tax

                return AgentResponse(
                    agent_name=self.agent_name,
                    suggested_price=float(total),
                    reasoning="Cancellation > 120s",
                    metadata={
                        "request_type": "CANCEL",
                        "held_seconds": held_seconds,
                        "base_fare": base_fare,
                        "penalty_base": penalty_base,
                        "tax": tax,
                        "gst_percent": 18.0,
                        "vehicle_type": context.vehicle_type,
                    },
                )

        if context.request_type == RequestType.NO_SHOW:
            if vehicle_lower in {"mini_bus", "bus_ac"} and held_seconds > 600.0:
                matrix = await fetch_vehicle_matrix_async(db_session, vehicle_lower)
                base_fare = float(matrix.get("base_fare") or 0.0) if matrix else 0.0
                per_km = float(matrix.get("per_km_rate") or 0.0) if matrix else 0.0
                per_min = float(matrix.get("per_minute_rate") or 0.0) if matrix else 0.0

                dist = max(float(context.distance_km or 0.0), 0.0)
                minutes = max(float(context.duration_min or 0.0), 0.0)
                full_fare = base_fare + (dist * per_km) + (minutes * per_min)

                return AgentResponse(
                    agent_name=self.agent_name,
                    suggested_price=float(full_fare),
                    reasoning="No-show > 600s",
                    metadata={
                        "request_type": "NO_SHOW",
                        "held_seconds": held_seconds,
                        "full_fare": full_fare,
                        "vehicle_type": context.vehicle_type,
                    },
                )

        city = (context.city_id or "").strip().upper() or "GLOBAL"
        vehicle_upper = (context.vehicle_type or "").strip().upper()
        competitor_key = f"COMPETITOR_PRICE_{city}_{vehicle_upper}"

        metric = await fetch_market_metric_async(db_session, city, context.vehicle_type)
        market_share: Optional[float] = None
        if metric and not is_stale(metric.get("updated_at"), stale_minutes=settings.MARKET_SIGNAL_STALE_MINUTES):
            try:
                market_share = float(metric.get("market_share_percent"))
            except Exception:
                market_share = None

        competitor_price: Optional[float] = None
        competitor = await fetch_market_signal_async(db_session, competitor_key)
        if competitor and not is_stale(competitor.get("updated_at"), stale_minutes=settings.MARKET_SIGNAL_STALE_MINUTES):
            value = competitor.get("value")
            if isinstance(value, (int, float)):
                competitor_price = float(value)
            elif isinstance(value, dict):
                for k in ["price", "competitor_price", "amount", "value"]:
                    if k in value:
                        try:
                            competitor_price = float(value[k])
                            break
                        except Exception:
                            competitor_price = None

        matrix = await fetch_vehicle_matrix_async(db_session, (context.vehicle_type or "").strip().lower())
        base_fare = None
        if matrix and matrix.get("base_fare") is not None:
            try:
                base_fare = float(matrix.get("base_fare"))
            except Exception:
                base_fare = None

        suggested: Optional[float] = None
        reasoning = "neutral"

        if vehicle_lower in {"jcb", "crane"} and context.duration_min and context.duration_min > settings.LONG_DURATION_MINUTES:
            if matrix and matrix.get("per_minute_rate") is not None and base_fare is not None:
                per_min = float(matrix.get("per_minute_rate") or 0)
                hourly_rate = base_fare + (60.0 * per_min)
                hours = max(float(context.duration_min) / 60.0, 1.0)
                suggested = hourly_rate * hours * (1.0 - float(settings.LONG_DURATION_HOURLY_DISCOUNT))
                reasoning = "long_duration_hourly_discount"

        if suggested is None and market_share is not None and market_share < 40.0 and competitor_price is not None:
            suggested = competitor_price * 0.90
            reasoning = "undercut_competitor"

        if suggested is not None and base_fare is not None:
            safety_floor = base_fare * 0.60
            if suggested < safety_floor:
                suggested = safety_floor
                reasoning = f"{reasoning}_clamped_to_safety"

        if suggested is None:
            return AgentResponse(
                agent_name=self.agent_name,
                reasoning="no_growth_action",
                metadata={
                    "market_share": market_share,
                    "competitor_price": competitor_price,
                    "vehicle_type": context.vehicle_type,
                },
            )

        return AgentResponse(
            agent_name=self.agent_name,
            suggested_price=float(suggested),
            reasoning=reasoning,
            metadata={
                "market_share": market_share,
                "competitor_price": competitor_price,
                "base_fare": base_fare,
                "vehicle_type": context.vehicle_type,
            },
        )

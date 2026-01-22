"""Nexus Package"""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentResponse, BaseAgent, RideContext
from app.core.config import settings
from app.core.database import fetch_market_signal_async, is_stale


class IntelAgent(BaseAgent):
    agent_name = "intel"

    async def run(self, context: RideContext, db_session: AsyncSession) -> AgentResponse:
        city = (context.city_id or "").strip().upper() or "GLOBAL"
        vehicle = (context.vehicle_type or "").strip().upper()
        key = f"COMPETITOR_PRICE_{city}_{vehicle}"

        record = await fetch_market_signal_async(db_session, key)
        if not record:
            return AgentResponse(agent_name=self.agent_name, reasoning="no_competitor_signal")

        updated_at = record.get("updated_at")
        if is_stale(updated_at, stale_minutes=settings.MARKET_SIGNAL_STALE_MINUTES):
            return AgentResponse(
                agent_name=self.agent_name,
                reasoning="stale_competitor_signal",
                metadata={"key": key, "updated_at": str(updated_at)},
            )

        value = record.get("value")
        price: Optional[float] = None

        if isinstance(value, (int, float)):
            price = float(value)
        elif isinstance(value, str):
            try:
                price = float(value)
            except Exception:
                price = None
        elif isinstance(value, dict):
            for k in ["price", "competitor_price", "amount", "value"]:
                if k in value:
                    try:
                        price = float(value[k])
                        break
                    except Exception:
                        price = None

        if price is None or price <= 0:
            return AgentResponse(
                agent_name=self.agent_name,
                reasoning="invalid_competitor_price",
                metadata={"key": key, "raw": value},
            )

        return AgentResponse(
            agent_name=self.agent_name,
            suggested_price=price,
            reasoning=f"Competitor active at ₹{int(round(price))} (Freshness: <{settings.MARKET_SIGNAL_STALE_MINUTES}m)",
            metadata={"key": key, "updated_at": str(updated_at), "raw": value},
        )

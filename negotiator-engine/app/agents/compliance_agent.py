"""Nexus Package"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentResponse, BaseAgent, RideContext
from app.core.config import settings
from app.core.database import fetch_vehicle_matrix_async


class ComplianceAgent(BaseAgent):
    agent_name = "compliance"

    async def run(self, context: RideContext, db_session: AsyncSession) -> AgentResponse:
        vehicle_code = (context.vehicle_type or "").strip().lower()
        matrix = await fetch_vehicle_matrix_async(db_session, vehicle_code)

        base_fare: Optional[float] = None
        if matrix and matrix.get("base_fare") is not None:
            try:
                base_fare = float(matrix.get("base_fare"))
            except Exception:
                base_fare = None

        if base_fare is None or base_fare <= 0:
            return AgentResponse(
                agent_name=self.agent_name,
                reasoning="no_base_fare",
                metadata={"vehicle_type": context.vehicle_type, "matrix": matrix},
            )

        boosted = False
        effective_base = base_fare
        if context.is_night_time:
            effective_base = base_fare * float(settings.NIGHT_MULTIPLIER)
            boosted = True

        floor = 0.5 * effective_base
        ceiling = 2.0 * effective_base

        return AgentResponse(
            agent_name=self.agent_name,
            price_floor=floor,
            price_ceiling=ceiling,
            suggested_price=None,
            reasoning="mvag_bounds",
            metadata={
                "base_fare": base_fare,
                "effective_base": effective_base,
                "night_boosted": boosted,
                "night_multiplier": float(settings.NIGHT_MULTIPLIER),
                "vehicle_type": context.vehicle_type,
            },
        )

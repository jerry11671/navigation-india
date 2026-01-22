"""Nexus Package"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field


class RequestType(str, Enum):
    QUOTE = "QUOTE"
    CANCEL = "CANCEL"
    NO_SHOW = "NO_SHOW"


class RideContext(BaseModel):
    trace_id: str = Field(min_length=1)
    city_id: str = Field(min_length=1)
    vehicle_type: str = Field(min_length=1)

    request_type: RequestType = RequestType.QUOTE
    booking_created_at_ms: Optional[int] = Field(default=None, ge=0)
    booking_timestamp_ms: Optional[int] = Field(default=None, ge=0)
    duration_held_ms: Optional[int] = Field(default=None, ge=0)
    cancellation_reason: Optional[str] = None

    customer_bid: Optional[float] = Field(default=None, ge=0.0)
    driver_floor: Optional[float] = Field(default=None, ge=0.0)
    driver_ceiling: Optional[float] = Field(default=None, ge=0.0)
    surge_multiplier: float = Field(default=1.0, ge=0.0)
    negotiation_round: int = Field(default=1, ge=1)

    distance_km: float = Field(default=0.0, ge=0.0)
    duration_min: float = Field(default=0.0, ge=0.0)

    walking_distance_m: float = Field(default=0.0, ge=0.0)

    driver_sub_tier: Literal["GOLD", "SILVER", "BASIC"] = "BASIC"

    is_night_time: bool = False
    is_shadow_mode: bool = False


class AgentResponse(BaseModel):
    agent_name: str

    price_floor: Optional[float] = None
    price_ceiling: Optional[float] = None
    suggested_price: Optional[float] = None

    reasoning: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BaseAgent(ABC):
    agent_name: str

    @abstractmethod
    async def run(self, context: RideContext, db_session) -> AgentResponse:
        raise NotImplementedError

    async def safe_run(self, context: RideContext, db_session) -> AgentResponse:
        try:
            resp = await self.run(context, db_session)
            if not resp.agent_name:
                resp.agent_name = getattr(self, "agent_name", self.__class__.__name__)
            return resp
        except Exception as e:
            return AgentResponse(
                agent_name=getattr(self, "agent_name", self.__class__.__name__),
                price_floor=None,
                price_ceiling=None,
                suggested_price=None,
                reasoning="neutral_on_error",
                metadata={"error": str(e)},
            )

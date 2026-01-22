"""Nexus Package"""

from __future__ import annotations

from typing import Dict, Optional

from app.agents.base import AgentResponse, RequestType, RideContext


def _clamp(value: float, lo: Optional[float], hi: Optional[float]) -> float:
    if lo is not None and value < lo:
        return lo
    if hi is not None and value > hi:
        return hi
    return value


class DirectorAgent:
    agent_name = "director"

    async def resolve(self, context: RideContext, votes: Dict[str, AgentResponse]) -> AgentResponse:
        growth = votes.get("growth")
        intel = votes.get("intel")
        compliance = votes.get("compliance")
        finance = votes.get("finance")

        if context.request_type in {RequestType.CANCEL, RequestType.NO_SHOW}:
            if growth and growth.suggested_price is not None:
                return AgentResponse(
                    agent_name=self.agent_name,
                    suggested_price=float(growth.suggested_price),
                    reasoning=str(growth.reasoning or "lifecycle_passthrough"),
                    metadata={
                        "request_type": str(context.request_type.value),
                        "growth": (growth.metadata or {}),
                    },
                )

        veto_reason = None
        veto_by = None
        for name, resp in votes.items():
            if resp and isinstance(resp.metadata, dict) and resp.metadata.get("veto") is True:
                veto_by = name
                veto_reason = str(resp.reasoning or "veto")
                break

        if veto_by:
            return AgentResponse(
                agent_name=self.agent_name,
                suggested_price=0.0,
                reasoning="vetoed",
                metadata={"veto_by": veto_by, "veto_reason": veto_reason},
            )

        baseline: Optional[float] = None
        if growth and growth.suggested_price is not None:
            baseline = float(growth.suggested_price)
        elif intel and intel.suggested_price is not None:
            baseline = float(intel.suggested_price)
        else:
            if compliance and isinstance(compliance.metadata, dict) and compliance.metadata.get("effective_base") is not None:
                try:
                    baseline = float(compliance.metadata.get("effective_base"))
                except Exception:
                    baseline = None

        if baseline is None:
            baseline = float(finance.price_floor) if finance and finance.price_floor is not None else 0.0

        discount_amount = 0.0
        if finance and isinstance(finance.metadata, dict) and finance.metadata.get("walking_discount_amount"):
            try:
                discount_amount = float(finance.metadata.get("walking_discount_amount") or 0.0)
            except Exception:
                discount_amount = 0.0

        if discount_amount > 0 and baseline is not None:
            baseline = max(float(baseline) - discount_amount, 0.0)

        finance_floor = float(finance.price_floor) if finance and finance.price_floor is not None else None
        comp_floor = float(compliance.price_floor) if compliance and compliance.price_floor is not None else None
        comp_ceiling = float(compliance.price_ceiling) if compliance and compliance.price_ceiling is not None else None

        price = float(baseline)
        if finance_floor is not None:
            price = max(price, finance_floor)

        deadlock = False
        if finance_floor is not None and comp_ceiling is not None and finance_floor > comp_ceiling:
            price = comp_ceiling
            deadlock = True
        else:
            price = _clamp(price, comp_floor, comp_ceiling)

        rounded = int(round(price)) if price is not None else 0

        ui_alert = " optimized for Gold Tier" if context.driver_sub_tier == "GOLD" else ""

        reasoning = "resolved"
        if deadlock:
            reasoning = "deadlock_legal_limit_wins"

        if discount_amount > 0:
            reasoning = f"{reasoning}_walking_discount"

        return AgentResponse(
            agent_name=self.agent_name,
            suggested_price=float(rounded),
            reasoning=reasoning,
            metadata={
                "baseline": baseline,
                "finance_floor": finance_floor,
                "compliance_floor": comp_floor,
                "compliance_ceiling": comp_ceiling,
                "deadlock": deadlock,
                "walking_discount_amount": discount_amount,
                "ui_alert": ui_alert,
            },
        )

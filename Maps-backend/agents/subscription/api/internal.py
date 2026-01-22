from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from domain.subscription_entities import SubscriptionTier as SubscriptionBillingTier

router = APIRouter(prefix="/internal", tags=["internal"])


class InternalStatusResponse(BaseModel):
    plan: str
    is_valid: bool


@router.get("/status/{user_id}", response_model=InternalStatusResponse)
async def get_internal_status(user_id: str, request: Request) -> InternalStatusResponse:
    subscription_state = getattr(request.app.state, "subscription_state", None)
    if not subscription_state:
        return InternalStatusResponse(plan="free", is_valid=False)

    plan = "free"
    is_valid = False
    subscription = subscription_state.repo.get_subscription(user_id)
    if subscription:
        tier_value = subscription.tier.value if hasattr(subscription.tier, "value") else str(subscription.tier)
        tier_value = str(tier_value).upper()
        if tier_value == SubscriptionBillingTier.ELITE.value:
            plan = "titanium"
        elif tier_value == SubscriptionBillingTier.PREMIUM.value:
            plan = "premium"
        is_valid = bool(subscription.is_active())

    return InternalStatusResponse(plan=plan, is_valid=is_valid)

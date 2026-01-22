from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agents.subscription.domain.subscription_logic import cancel_subscription as cancel_subscription_logic


router = APIRouter(tags=["🎫 Subscriptions"])


class CancelSubscriptionRequest(BaseModel):
    user_id: str = Field(min_length=1)


@router.post("/subscription/cancel")
async def cancel_subscription(body: CancelSubscriptionRequest, request: Request) -> Dict[str, Any]:
    subscription_state = getattr(request.app.state, "subscription_state", None)
    if not subscription_state:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        return cancel_subscription_logic(
            body.user_id,
            subscription_state.repo,
            subscription_state.logger,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Cancellation failed")

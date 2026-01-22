from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from domain.interfaces import IRepository, ILogger
from domain.subscription_entities import SubscriptionStatus


def cancel_subscription(user_id: str, repo: IRepository, logger: ILogger) -> Dict[str, Any]:
    subscription = repo.get_subscription(user_id)
    if not subscription:
        raise ValueError("Subscription not found")

    if subscription.status == SubscriptionStatus.CANCELED_PENDING:
        return {
            "status": "canceled_pending",
            "premium_until": subscription.current_period_end,
        }

    now = datetime.utcnow().isoformat()
    subscription.auto_renew = False
    subscription.cancel_at_period_end = True
    subscription.status = SubscriptionStatus.CANCELED_PENDING
    subscription.cancelled_at = subscription.cancelled_at or now
    subscription.updated_at = now

    repo.save_subscription(subscription)

    logger.info(
        f"Subscription cancellation scheduled for user {user_id} until {subscription.current_period_end}"
    )

    return {
        "status": "canceled_pending",
        "premium_until": subscription.current_period_end,
    }

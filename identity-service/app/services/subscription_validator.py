"""Subscription validation rules and business logic enforcement"""
from datetime import datetime
from decimal import Decimal
from typing import Optional, Tuple

from app.models.subscription import (
    VehicleSubscription,
    SubscriptionTier,
    SubscriptionStatus,
    BillingCycle,
)


class SubscriptionValidator:
    """
    Enforces strict business rules for subscription management.
    
    CORE PRINCIPLES:
    1. NO REFUNDS - Once paid, driver gets full period regardless of cancellation
    2. Expiration notifications ONLY sent if auto-renew is cancelled
    3. Subscription remains ACTIVE until expiry date
    4. Auto-billing happens for auto_renew=True subscriptions
    """

    @staticmethod
    def validate_no_refund_policy(subscription: VehicleSubscription) -> Tuple[bool, str]:
        """
        Validate that no refund is given when cancelling.
        
        Returns: (is_valid, message)
        """
        if subscription.status != SubscriptionStatus.ACTIVE.value:
            return False, "Cannot cancel inactive subscription"
        
        if subscription.subscription_tier == SubscriptionTier.FREE.value:
            return False, "Cannot cancel FREE tier - nothing to cancel"
        
        if not subscription.auto_renew:
            return False, "Subscription already cancelled - auto-renewal is disabled"
        
        # Calculate remaining value
        now = datetime.utcnow()
        if subscription.expires_at <= now:
            return False, "Subscription already expired"
        
        remaining_days = (subscription.expires_at - now).days
        total_days = (subscription.expires_at - subscription.started_at).days
        
        # Validate: No refund regardless of remaining time
        return True, (
            f"Cancellation allowed. Driver retains {remaining_days} days of {total_days} days paid. "
            f"NO REFUND will be issued."
        )

    @staticmethod
    def should_send_expiration_notification(subscription: VehicleSubscription) -> bool:
        """
        Determine if expiration notification should be sent.
        
        RULE: Only send if auto_renew is FALSE (user cancelled).
        If auto_renew is TRUE, system will auto-bill, so no warning needed.
        """
        # Must be active and premium
        if subscription.status != SubscriptionStatus.ACTIVE.value:
            return False
        
        if subscription.subscription_tier != SubscriptionTier.PREMIUM.value:
            return False
        
        # Must not be expired yet
        if subscription.expires_at <= datetime.utcnow():
            return False
        
        # CRITICAL: Only send if auto-renew is disabled
        if subscription.auto_renew:
            return False
        
        return True

    @staticmethod
    def validate_subscription_active_period(subscription: VehicleSubscription) -> bool:
        """
        Validate that subscription is within its paid active period.
        
        RULE: Subscription is active from started_at to expires_at,
        regardless of cancellation status.
        """
        now = datetime.utcnow()
        return (
            subscription.status == SubscriptionStatus.ACTIVE.value
            and subscription.started_at <= now <= subscription.expires_at
        )

    @staticmethod
    def calculate_remaining_value(subscription: VehicleSubscription) -> dict:
        """
        Calculate remaining value of subscription (for display, NOT for refund).
        
        Returns dict with remaining_days, total_days, percentage_used, amount_paid
        """
        now = datetime.utcnow()
        
        if subscription.expires_at <= now:
            return {
                "remaining_days": 0,
                "total_days": (subscription.expires_at - subscription.started_at).days,
                "percentage_used": 100.0,
                "amount_paid": subscription.amount_inr,
                "refund_amount": Decimal("0.00"),  # Always zero
            }
        
        remaining_days = (subscription.expires_at - now).days
        total_days = (subscription.expires_at - subscription.started_at).days
        
        if total_days > 0:
            percentage_used = ((total_days - remaining_days) / total_days) * 100
        else:
            percentage_used = 0.0
        
        return {
            "remaining_days": remaining_days,
            "total_days": total_days,
            "percentage_used": round(percentage_used, 2),
            "amount_paid": subscription.amount_inr,
            "refund_amount": Decimal("0.00"),  # NO REFUNDS EVER
        }

    @staticmethod
    def validate_auto_billing_eligibility(subscription: VehicleSubscription) -> Tuple[bool, str]:
        """
        Validate if subscription is eligible for auto-billing.
        
        Returns: (is_eligible, reason)
        """
        if subscription.status != SubscriptionStatus.ACTIVE.value:
            return False, "Subscription not active"
        
        if subscription.subscription_tier != SubscriptionTier.PREMIUM.value:
            return False, "Not a premium subscription"
        
        if not subscription.auto_renew:
            return False, "Auto-renewal disabled by user"
        
        if not subscription.next_billing_date:
            return False, "No billing date set"
        
        now = datetime.utcnow()
        if subscription.next_billing_date > now:
            return False, f"Billing date not reached yet: {subscription.next_billing_date}"
        
        return True, "Eligible for auto-billing"

    @staticmethod
    def get_cancellation_message(subscription: VehicleSubscription) -> str:
        """
        Generate appropriate cancellation confirmation message.
        """
        remaining_info = SubscriptionValidator.calculate_remaining_value(subscription)
        
        return (
            f"✓ Auto-renewal cancelled successfully.\n\n"
            f"Your premium subscription remains ACTIVE until {subscription.expires_at.strftime('%B %d, %Y')}.\n\n"
            f"Remaining access: {remaining_info['remaining_days']} days\n"
            f"Amount paid: ₹{subscription.amount_inr}\n"
            f"Refund: ₹0.00 (NO REFUNDS as per policy)\n\n"
            f"You will receive expiration notifications as your subscription end date approaches.\n"
            f"You can re-subscribe anytime before expiration."
        )

    @staticmethod
    def validate_upgrade_request(
        current_subscription: Optional[VehicleSubscription],
        new_billing_cycle: BillingCycle,
    ) -> Tuple[bool, str]:
        """
        Validate subscription upgrade request.
        """
        # Can always upgrade from FREE or no subscription
        if not current_subscription:
            return True, "New subscription"
        
        if current_subscription.subscription_tier == SubscriptionTier.FREE.value:
            return True, "Upgrading from FREE tier"
        
        # If already premium and active, must wait for expiry or cancel first
        if (
            current_subscription.subscription_tier == SubscriptionTier.PREMIUM.value
            and current_subscription.status == SubscriptionStatus.ACTIVE.value
            and current_subscription.expires_at > datetime.utcnow()
        ):
            remaining_days = (current_subscription.expires_at - datetime.utcnow()).days
            return False, (
                f"You already have an active premium subscription with {remaining_days} days remaining. "
                f"Please wait for it to expire or contact support for changes."
            )
        
        return True, "Eligible for upgrade"

    @staticmethod
    def enforce_business_rules(subscription: VehicleSubscription) -> list[str]:
        """
        Enforce all business rules and return list of violations.
        
        Returns: List of violation messages (empty if all rules pass)
        """
        violations = []
        
        # Rule 1: No negative remaining days
        if subscription.expires_at < subscription.started_at:
            violations.append("VIOLATION: Expiry date before start date")
        
        # Rule 2: Amount must be positive for premium
        if subscription.subscription_tier == SubscriptionTier.PREMIUM.value:
            if subscription.amount_inr <= 0:
                violations.append("VIOLATION: Premium subscription with zero amount")
        
        # Rule 3: FREE tier must have zero amount
        if subscription.subscription_tier == SubscriptionTier.FREE.value:
            if subscription.amount_inr != 0:
                violations.append("VIOLATION: FREE tier with non-zero amount")
        
        # Rule 4: Cancelled subscription must have cancelled_at timestamp
        if not subscription.auto_renew and subscription.subscription_tier == SubscriptionTier.PREMIUM.value:
            if not subscription.cancelled_at:
                violations.append("VIOLATION: Cancelled subscription missing cancelled_at timestamp")
        
        # Rule 5: Active subscription must not be expired
        if subscription.status == SubscriptionStatus.ACTIVE.value:
            if subscription.expires_at <= datetime.utcnow():
                violations.append("VIOLATION: Active subscription is expired")
        
        # Rule 6: Next billing date only if auto_renew is true
        if not subscription.auto_renew and subscription.next_billing_date:
            violations.append("VIOLATION: Cancelled subscription has next_billing_date set")
        
        return violations

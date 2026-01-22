"""
Subscription Service - Manages premium subscriptions with flexible month-end cancellation.

Handles subscription lifecycle, expiry calculation, and access control.
Now integrates with Entitlement system for capability-based gating.
"""

from typing import Optional
from datetime import datetime

from domain.subscription_entities import Subscription, SubscriptionTier, SubscriptionStatus
from domain.entitlement_entities import UserEntitlements, Capability
from domain.interfaces import IRepository, ILogger
from shared.calendar_service import CalendarService


class SubscriptionService:
    """
    Service for managing passenger subscriptions.
    
    Handles flexible month-end expiry calculation and cancel_at_period_end logic.
    """
    
    def __init__(self, repo: IRepository, logger: ILogger):
        """
        Initialize SubscriptionService.
        
        Args:
            repo: Repository adapter
            logger: Logger instance
        """
        self.repo = repo
        self.logger = logger
        self.calendar_service = CalendarService()
    
    def get_active_subscription(self, passenger_id: str) -> Optional[Subscription]:
        """
        Get active subscription for a passenger.
        
        Checks if subscription is active (not expired, not cancelled, or cancel_at_period_end=True).
        
        Args:
            passenger_id: Passenger identifier
            
        Returns:
            Active Subscription or None
        """
        try:
            subscription = self.repo.get_subscription(passenger_id)
            if not subscription:
                return None
            
            # Check if subscription is active
            if subscription.is_active():
                return subscription
            
            # If expired, update status
            if subscription.status == SubscriptionStatus.PENDING_CANCELLATION:
                expiry = datetime.fromisoformat(subscription.expiry_date.replace("Z", "+00:00"))
                if datetime.utcnow() >= expiry:
                    subscription.status = SubscriptionStatus.EXPIRED
                    self.repo.save_subscription(subscription)
                    self.logger.info(f"Subscription {subscription.subscription_id} expired for passenger {passenger_id}")
                    return None
            
            return None
        except Exception as e:
            self.logger.error(f"Failed to get subscription for passenger {passenger_id}: {e}")
            return None
    
    def has_premium_access(self, passenger_id: str) -> bool:
        """
        Check if passenger has active premium subscription.
        
        Gateway uses this to allow access to premium features until expiry_date.
        Even if cancel_at_period_end=True, access continues until expiry.
        
        Args:
            passenger_id: Passenger identifier
            
        Returns:
            True if passenger has active premium subscription
        """
        subscription = self.get_active_subscription(passenger_id)
        if not subscription:
            return False
        
        # Check if tier is premium
        return subscription.tier in [SubscriptionTier.PREMIUM, SubscriptionTier.ELITE]
    
    def cancel_subscription(self, passenger_id: str, at_period_end: bool = True) -> bool:
        """
        Cancel subscription with prorated access.
        
        If user cancels on Jan 15th, they get access until Jan 31st (end of month).
        
        Args:
            passenger_id: Passenger identifier
            at_period_end: If True, subscription remains active until month-end (prorated)
            
        Returns:
            True if cancelled successfully
        """
        try:
            subscription = self.repo.get_subscription(passenger_id)
            if not subscription:
                self.logger.warning(f"No subscription found for passenger {passenger_id}")
                return False
            
            if at_period_end:
                # Calculate prorated expiry (end of current month)
                prorated_expiry = self.calendar_service.calculate_prorated_expiry(
                    datetime.fromisoformat(subscription.start_date.replace("Z", "+00:00"))
                )
                subscription.expiry_date = prorated_expiry.isoformat()
                subscription.cancel(at_period_end=True)
            else:
                subscription.cancel(at_period_end=False)
            
            self.repo.save_subscription(subscription)
            
            # Track cancellation for churn monitoring
            self._track_cancellation(passenger_id, subscription.tier)
            
            # Broadcast cancellation via Redis Pub/Sub
            try:
                from shared.redis_client import get_redis
                import json
                redis = get_redis()
                update_message = {
                    "type": "subscription_cancelled",
                    "user_id": passenger_id,
                    "tier": subscription.tier.value,
                    "expiry_date": subscription.expiry_date,
                    "timestamp": datetime.utcnow().isoformat()
                }
                redis.publish("subscription_updates", json.dumps(update_message))
            except Exception as e:
                self.logger.warning(f"Failed to broadcast cancellation: {e}")
            
            if at_period_end:
                self.logger.info(
                    f"Subscription {subscription.subscription_id} marked for cancellation at period end "
                    f"(prorated expiry: {subscription.expiry_date})"
                )
            else:
                self.logger.info(
                    f"Subscription {subscription.subscription_id} cancelled immediately for passenger {passenger_id}"
                )
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to cancel subscription for passenger {passenger_id}: {e}")
            return False
    
    def _track_cancellation(self, passenger_id: str, tier: SubscriptionTier):
        """Track cancellation for churn monitoring."""
        try:
            from shared.redis_client import get_redis
            redis = get_redis()
            
            # Track cancellation timestamp
            cancellation_key = f"cancellation:{passenger_id}"
            redis.setex(cancellation_key, 86400, datetime.utcnow().isoformat())  # 24h TTL
            
            # Add to hourly cancellation set
            hour_key = datetime.utcnow().strftime("%Y-%m-%d-%H")
            cancellation_set = f"cancellations:hour:{hour_key}"
            redis.sadd(cancellation_set, passenger_id)
            redis.expire(cancellation_set, 7200)  # 2 hour TTL
            
            # Track by tier
            tier_cancellation_set = f"cancellations:tier:{tier.value}:{hour_key}"
            redis.sadd(tier_cancellation_set, passenger_id)
            redis.expire(tier_cancellation_set, 7200)
            
        except Exception as e:
            self.logger.warning(f"Failed to track cancellation: {e}")
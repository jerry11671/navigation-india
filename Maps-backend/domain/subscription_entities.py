"""
Subscription Domain Entities - Premium service tiers and flexible month-end cancellation.

Pure business objects with no infrastructure dependencies.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
import calendar


class SubscriptionTier(str, Enum):
    """Subscription tier enumeration."""
    STANDARD = "STANDARD"
    PREMIUM = "PREMIUM"
    ELITE = "ELITE"


class SubscriptionStatus(str, Enum):
    """Subscription status enumeration."""
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    PENDING_CANCELLATION = "PENDING_CANCELLATION"  # cancel_at_period_end=True
    CANCELED_PENDING = "PENDING_CANCELLATION"


@dataclass
class Subscription:
    """
    Subscription entity with flexible month-end expiry calculation.
    
    Calculates ExpiryDate based on actual calendar month length (28/29/30/31 days).
    """
    subscription_id: str
    passenger_id: str
    tier: SubscriptionTier
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    start_date: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    expiry_date: str = field(default_factory=lambda: _calculate_month_end().isoformat())
    auto_renew: bool = True
    cancel_at_period_end: bool = False
    cancelled_at: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def create_new(cls, passenger_id: str, tier: SubscriptionTier) -> "Subscription":
        """
        Create a new subscription with month-end expiry.
        
        Calculates expiry date based on actual calendar month length.
        """
        import uuid
        start_date = datetime.utcnow()
        expiry_date = _calculate_month_end(start_date)
        
        return cls(
            subscription_id=f"sub-{uuid.uuid4().hex[:12]}",
            passenger_id=passenger_id,
            tier=tier,
            status=SubscriptionStatus.ACTIVE,
            start_date=start_date.isoformat(),
            expiry_date=expiry_date.isoformat(),
            cancel_at_period_end=False
        )

    @property
    def current_period_end(self) -> str:
        return self.expiry_date

    @current_period_end.setter
    def current_period_end(self, value: str) -> None:
        self.expiry_date = value
    
    def is_active(self) -> bool:
        """Check if subscription is currently active."""
        if self.status == SubscriptionStatus.EXPIRED:
            return False
        
        if self.status == SubscriptionStatus.CANCELLED and not self.cancel_at_period_end:
            return False
        
        # Check expiry date
        expiry = datetime.fromisoformat(self.expiry_date.replace("Z", "+00:00"))
        if datetime.utcnow() >= expiry:
            return False
        
        return True
    
    def cancel(self, at_period_end: bool = True) -> "Subscription":
        """
        Cancel subscription.
        
        Args:
            at_period_end: If True, subscription remains active until expiry_date
        """
        if at_period_end:
            self.status = SubscriptionStatus.PENDING_CANCELLATION
            self.cancel_at_period_end = True
        else:
            self.status = SubscriptionStatus.CANCELLED
            self.cancel_at_period_end = False

        self.auto_renew = False
        
        self.cancelled_at = datetime.utcnow().isoformat()
        self.updated_at = datetime.utcnow().isoformat()
        
        return self
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "subscription_id": self.subscription_id,
            "passenger_id": self.passenger_id,
            "tier": self.tier.value,
            "status": self.status.value,
            "start_date": self.start_date,
            "expiry_date": self.expiry_date,
            "auto_renew": self.auto_renew,
            "cancel_at_period_end": self.cancel_at_period_end,
            "cancelled_at": self.cancelled_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Subscription":
        """Create from dictionary."""
        cancel_at_period_end = _parse_bool(data.get("cancel_at_period_end"), False)
        auto_renew_raw = data.get("auto_renew")
        if auto_renew_raw is None:
            auto_renew = not cancel_at_period_end
        else:
            auto_renew = _parse_bool(auto_renew_raw, True)
        return cls(
            subscription_id=data["subscription_id"],
            passenger_id=data["passenger_id"],
            tier=SubscriptionTier(data["tier"]),
            status=SubscriptionStatus(data.get("status", "ACTIVE")),
            start_date=data.get("start_date", datetime.utcnow().isoformat()),
            expiry_date=data.get("expiry_date", _calculate_month_end().isoformat()),
            auto_renew=auto_renew,
            cancel_at_period_end=cancel_at_period_end,
            cancelled_at=data.get("cancelled_at"),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            updated_at=data.get("updated_at", datetime.utcnow().isoformat()),
            metadata=data.get("metadata", {})
        )


def _parse_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        v = value.strip().lower()
        if v in {"true", "1", "yes", "y", "t"}:
            return True
        if v in {"false", "0", "no", "n", "f"}:
            return False
    return default


def _calculate_month_end(start_date: Optional[datetime] = None) -> datetime:
    """
    Calculate month-end date based on actual calendar month length.
    
    If start_date is in January (31 days), expiry is Jan 31.
    If start_date is in February (28/29 days), expiry is Feb 28/29.
    If start_date is in April (30 days), expiry is Apr 30.
    
    Args:
        start_date: Start date (defaults to now)
        
    Returns:
        Expiry date at end of current month
    """
    if start_date is None:
        start_date = datetime.utcnow()
    
    # Get last day of current month
    year = start_date.year
    month = start_date.month
    last_day = calendar.monthrange(year, month)[1]
    
    # Create expiry date at end of month (23:59:59)
    expiry_date = datetime(year, month, last_day, 23, 59, 59)
    
    return expiry_date

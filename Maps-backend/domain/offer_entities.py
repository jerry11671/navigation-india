"""
Offer Management Domain Entities.

Pure business objects for offer management system.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class OfferTarget(str, Enum):
    """Offer target audience."""
    RIDER = "RIDER"
    DRIVER = "DRIVER"
    ALL = "ALL"


class OfferStatus(str, Enum):
    """Offer status."""
    DRAFT = "DRAFT"
    LIVE = "LIVE"
    STOPPED = "STOPPED"
    EXPIRED = "EXPIRED"


class DiscountType(str, Enum):
    """Discount calculation type."""
    PERCENTAGE = "PERCENTAGE"
    FLAT_AMOUNT = "FLAT_AMOUNT"
    MAX_OF_BOTH = "MAX_OF_BOTH"


class FrequencyType(str, Enum):
    """Offer frequency constraint."""
    FIRST_X_RIDES = "FIRST_X_RIDES"
    EVERY_X_RIDES = "EVERY_X_RIDES"


@dataclass
class DiscountLogic:
    """Discount logic configuration."""
    discount_type: DiscountType
    percentage: Optional[float] = None  # e.g., 10.0 for 10%
    flat_amount: Optional[float] = None  # e.g., 5.0 for ₹5
    max_discount_cap: Optional[float] = None  # Maximum discount per ride
    
    def calculate_discount(self, ride_amount: float) -> float:
        """
        Calculate discount amount based on logic.
        
        Args:
            ride_amount: Original ride amount
            
        Returns:
            Discount amount
        """
        discounts = []
        
        if self.discount_type == DiscountType.PERCENTAGE and self.percentage:
            discounts.append(ride_amount * (self.percentage / 100))
        
        if self.discount_type == DiscountType.FLAT_AMOUNT and self.flat_amount:
            discounts.append(self.flat_amount)
        
        if self.discount_type == DiscountType.MAX_OF_BOTH:
            if self.percentage:
                discounts.append(ride_amount * (self.percentage / 100))
            if self.flat_amount:
                discounts.append(self.flat_amount)
        
        if not discounts:
            return 0.0
        
        discount = max(discounts) if self.discount_type == DiscountType.MAX_OF_BOTH else discounts[0]
        
        # Apply cap if set
        if self.max_discount_cap:
            discount = min(discount, self.max_discount_cap)
        
        return round(discount, 2)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "discount_type": self.discount_type.value,
            "percentage": self.percentage,
            "flat_amount": self.flat_amount,
            "max_discount_cap": self.max_discount_cap
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DiscountLogic":
        """Create from dictionary."""
        return cls(
            discount_type=DiscountType(data["discount_type"]),
            percentage=data.get("percentage"),
            flat_amount=data.get("flat_amount"),
            max_discount_cap=data.get("max_discount_cap")
        )


@dataclass
class OfferConstraint:
    """Offer constraint configuration."""
    frequency_type: Optional[FrequencyType] = None
    frequency_value: Optional[int] = None  # X in "First X rides" or "Every X rides"
    start_date: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    end_date: Optional[str] = None
    target_user_id: Optional[str] = None  # Specific user ID or None for 'ALL'
    is_private: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "frequency_type": self.frequency_type.value if self.frequency_type else None,
            "frequency_value": self.frequency_value,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "target_user_id": self.target_user_id,
            "is_private": self.is_private
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OfferConstraint":
        """Create from dictionary."""
        return cls(
            frequency_type=FrequencyType(data["frequency_type"]) if data.get("frequency_type") else None,
            frequency_value=data.get("frequency_value"),
            start_date=data.get("start_date", datetime.utcnow().isoformat()),
            end_date=data.get("end_date"),
            target_user_id=data.get("target_user_id"),
            is_private=data.get("is_private", False)
        )


@dataclass
class OfferMetrics:
    """Real-time offer metrics."""
    redemption_count: int = 0
    burn_rate: float = 0.0  # Total discount given
    attributed_revenue: float = 0.0  # Total revenue from offer users
    new_user_count: int = 0
    returning_user_count: int = 0
    
    @property
    def roi(self) -> float:
        """Calculate ROI: (Attributed Revenue - Burn Rate) / Burn Rate."""
        if self.burn_rate == 0:
            return 0.0
        return round((self.attributed_revenue - self.burn_rate) / self.burn_rate, 2)
    
    @property
    def new_user_percentage(self) -> float:
        """Calculate new user percentage."""
        total = self.new_user_count + self.returning_user_count
        if total == 0:
            return 0.0
        return round((self.new_user_count / total) * 100, 2)
    
    @property
    def returning_user_percentage(self) -> float:
        """Calculate returning user percentage."""
        total = self.new_user_count + self.returning_user_count
        if total == 0:
            return 0.0
        return round((self.returning_user_count / total) * 100, 2)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "redemption_count": self.redemption_count,
            "burn_rate": self.burn_rate,
            "attributed_revenue": self.attributed_revenue,
            "roi": self.roi,
            "new_user_count": self.new_user_count,
            "returning_user_count": self.returning_user_count,
            "new_user_percentage": self.new_user_percentage,
            "returning_user_percentage": self.returning_user_percentage
        }


@dataclass
class Offer:
    """Offer entity."""
    offer_id: str
    label: str
    target: OfferTarget
    status: OfferStatus = OfferStatus.DRAFT
    discount_logic: Optional[DiscountLogic] = None
    constraint: Optional[OfferConstraint] = None
    budget_cap: Optional[float] = None  # Budget cap for killswitch
    metrics: OfferMetrics = field(default_factory=OfferMetrics)
    created_by: Optional[str] = None  # Admin ID
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_active(self) -> bool:
        """Check if offer is currently active."""
        if self.status != OfferStatus.LIVE:
            return False
        
        if not self.constraint:
            return True
        
        now = datetime.utcnow()
        start = datetime.fromisoformat(self.constraint.start_date.replace('Z', '+00:00'))
        
        if start > now:
            return False
        
        if self.constraint.end_date:
            end = datetime.fromisoformat(self.constraint.end_date.replace('Z', '+00:00'))
            if end < now:
                return False
        
        return True
    
    def check_budget_cap(self) -> bool:
        """Check if budget cap is exceeded."""
        if not self.budget_cap:
            return False
        return self.metrics.burn_rate >= self.budget_cap
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "offer_id": self.offer_id,
            "label": self.label,
            "target": self.target.value,
            "status": self.status.value,
            "discount_logic": self.discount_logic.to_dict() if self.discount_logic else None,
            "constraint": self.constraint.to_dict() if self.constraint else None,
            "budget_cap": self.budget_cap,
            "metrics": self.metrics.to_dict(),
            "created_by": self.created_by,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
            "is_active": self.is_active()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Offer":
        """Create from dictionary."""
        return cls(
            offer_id=data["offer_id"],
            label=data["label"],
            target=OfferTarget(data["target"]),
            status=OfferStatus(data.get("status", "DRAFT")),
            discount_logic=DiscountLogic.from_dict(data["discount_logic"]) if data.get("discount_logic") else None,
            constraint=OfferConstraint.from_dict(data["constraint"]) if data.get("constraint") else None,
            budget_cap=data.get("budget_cap"),
            metrics=OfferMetrics(**data.get("metrics", {})),
            created_by=data.get("created_by"),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            updated_at=data.get("updated_at", datetime.utcnow().isoformat()),
            metadata=data.get("metadata", {})
        )


@dataclass
class OfferRedemption:
    """Offer redemption record."""
    redemption_id: str
    offer_id: str
    user_id: str
    user_type: str  # 'rider' or 'driver'
    ride_id: Optional[str] = None
    discount_amount: float = 0.0
    ride_amount: float = 0.0
    is_new_user: bool = False
    redeemed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "redemption_id": self.redemption_id,
            "offer_id": self.offer_id,
            "user_id": self.user_id,
            "user_type": self.user_type,
            "ride_id": self.ride_id,
            "discount_amount": self.discount_amount,
            "ride_amount": self.ride_amount,
            "is_new_user": self.is_new_user,
            "redeemed_at": self.redeemed_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OfferRedemption":
        """Create from dictionary."""
        return cls(
            redemption_id=data["redemption_id"],
            offer_id=data["offer_id"],
            user_id=data["user_id"],
            user_type=data["user_type"],
            ride_id=data.get("ride_id"),
            discount_amount=data.get("discount_amount", 0.0),
            ride_amount=data.get("ride_amount", 0.0),
            is_new_user=data.get("is_new_user", False),
            redeemed_at=data.get("redeemed_at", datetime.utcnow().isoformat()),
            metadata=data.get("metadata", {})
        )


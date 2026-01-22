"""
Entitlement Domain Entities - Capability-based feature gating.

Pure business objects with no infrastructure dependencies.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum


class SubscriptionTier(str, Enum):
    """Subscription tier enumeration."""
    BASIC = "BASIC"
    PREMIUM = "PREMIUM"
    ENTERPRISE = "ENTERPRISE"


class Capability(str, Enum):
    """Feature capabilities that can be gated."""
    CAN_SELECT_LADY_DRIVER = "can_select_lady_driver"
    EXTRA_CABIN_BAG_ALLOWED = "extra_cabin_bag_allowed"
    MAX_BOOKING_WINDOW_HOURS = "max_booking_window_hours"
    ELITE_MATCH = "elite_match"
    PRIORITY_SUPPORT = "priority_support"
    MULTI_CITY_BOOKING = "multi_city_booking"
    CANCELLATION_WAIVER = "cancellation_waiver"
    SURGE_PRICE_PROTECTION = "surge_price_protection"


@dataclass
class PlanDefinition:
    """
    Plan definition with capability mappings.
    
    This is the single source of truth for what features each tier has.
    """
    tier: SubscriptionTier
    name: str
    capabilities: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def has_capability(self, capability: Capability) -> bool:
        """Check if plan has a specific capability."""
        return self.capabilities.get(capability.value, False) is True
    
    def get_capability_value(self, capability: Capability, default: Any = None) -> Any:
        """Get capability value (for numeric capabilities like max_booking_window_hours)."""
        return self.capabilities.get(capability.value, default)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "tier": self.tier.value,
            "name": self.name,
            "capabilities": self.capabilities,
            "enabled": self.enabled,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlanDefinition":
        """Create from dictionary."""
        return cls(
            tier=SubscriptionTier(data["tier"]),
            name=data["name"],
            capabilities=data.get("capabilities", {}),
            enabled=data.get("enabled", True),
            metadata=data.get("metadata", {})
        )


@dataclass
class UserEntitlements:
    """
    User entitlements based on their active subscription.
    
    This is what agents query to check feature access.
    """
    user_id: str
    tier: SubscriptionTier
    capabilities: Dict[str, Any] = field(default_factory=dict)
    valid_until: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    subscription_id: Optional[str] = None
    is_active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def has_capability(self, capability: Capability) -> bool:
        """Check if user has a specific capability."""
        return self.capabilities.get(capability.value, False) is True
    
    def get_capability_value(self, capability: Capability, default: Any = None) -> Any:
        """Get capability value."""
        return self.capabilities.get(capability.value, default)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "user_id": self.user_id,
            "tier": self.tier.value,
            "capabilities": self.capabilities,
            "valid_until": self.valid_until,
            "subscription_id": self.subscription_id,
            "is_active": self.is_active,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserEntitlements":
        """Create from dictionary."""
        return cls(
            user_id=data["user_id"],
            tier=SubscriptionTier(data["tier"]),
            capabilities=data.get("capabilities", {}),
            valid_until=data.get("valid_until", datetime.utcnow().isoformat()),
            subscription_id=data.get("subscription_id"),
            is_active=data.get("is_active", True),
            metadata=data.get("metadata", {})
        )


@dataclass
class FeatureUsage:
    """Feature usage tracking for heatmap."""
    capability: Capability
    user_id: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "capability": self.capability.value,
            "user_id": self.user_id,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }

"""
Driver Badge System - Monthly Performance Recognition

Awards badges based on behavior scores and promotes safe drivers to customers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class BadgeLevel(str, Enum):
    GOLD = "gold"
    SILVER = "silver"
    BRONZE = "bronze"
    STANDARD = "standard"
    PROBATION = "probation"


@dataclass
class BadgeConfig:
    """Badge configuration with benefits."""
    level: BadgeLevel
    name: str
    icon: str
    color: str
    glow_effect: bool
    description: str
    commission_rate: float
    priority_dispatch: bool
    premium_support: bool
    visibility_boost: int  # % boost in customer search results


# Badge configurations
BADGE_CONFIGS = {
    BadgeLevel.GOLD: BadgeConfig(
        level=BadgeLevel.GOLD,
        name="Gold Star Driver",
        icon="⭐",
        color="#FFD700",
        glow_effect=True,
        description="Top 10% - Exceptional safety and service excellence",
        commission_rate=0.0,  # 0% commission
        priority_dispatch=True,
        premium_support=True,
        visibility_boost=50,  # 50% more likely to be shown to customers
    ),
    BadgeLevel.SILVER: BadgeConfig(
        level=BadgeLevel.SILVER,
        name="Silver Shield Driver",
        icon="🛡️",
        color="#C0C0C0",
        glow_effect=True,
        description="Top 30% - Excellent safety record and reliability",
        commission_rate=10.0,  # 10% commission
        priority_dispatch=True,
        premium_support=False,
        visibility_boost=30,
    ),
    BadgeLevel.BRONZE: BadgeConfig(
        level=BadgeLevel.BRONZE,
        name="Bronze Badge Driver",
        icon="🥉",
        color="#CD7F32",
        glow_effect=False,
        description="Top 50% - Good safety standards and service",
        commission_rate=15.0,  # 15% commission
        priority_dispatch=False,
        premium_support=False,
        visibility_boost=10,
    ),
    BadgeLevel.STANDARD: BadgeConfig(
        level=BadgeLevel.STANDARD,
        name="Verified Driver",
        icon="✓",
        color="#6C757D",
        glow_effect=False,
        description="Meets all safety and service standards",
        commission_rate=20.0,  # 20% commission
        priority_dispatch=False,
        premium_support=False,
        visibility_boost=0,
    ),
    BadgeLevel.PROBATION: BadgeConfig(
        level=BadgeLevel.PROBATION,
        name="Under Review",
        icon="⚠️",
        color="#DC3545",
        glow_effect=False,
        description="Performance improvement required",
        commission_rate=25.0,  # 25% commission (penalty)
        priority_dispatch=False,
        premium_support=False,
        visibility_boost=-50,  # Shown less to customers
    ),
}


class BadgeSystem:
    """
    Manages driver badge lifecycle and benefits.
    
    Features:
    - Monthly badge calculation and award
    - Real-time badge display to customers
    - Commission rate adjustment based on badge
    - Priority dispatch for Gold/Silver drivers
    - Visibility boost in customer search
    """
    
    def __init__(self, redis_client=None, db_session=None):
        self.redis = redis_client
        self.db = db_session
    
    def get_badge_for_customer_display(self, driver_id: str) -> Dict[str, any]:
        """
        Get badge information for customer-facing display.
        
        Shows badge, description, and trust indicators.
        Does NOT expose commission rates or internal metrics.
        
        Args:
            driver_id: Driver identifier
            
        Returns:
            Customer-safe badge information
        """
        # Get badge from Redis cache
        if self.redis:
            badge_level_str = self.redis.get(f"driver:badge:{driver_id}")
            if badge_level_str:
                badge_level = BadgeLevel(badge_level_str.decode() if isinstance(badge_level_str, bytes) else badge_level_str)
            else:
                badge_level = BadgeLevel.STANDARD
        else:
            badge_level = BadgeLevel.STANDARD
        
        config = BADGE_CONFIGS[badge_level]
        
        # Customer-safe information (NO commission rates, NO internal metrics)
        return {
            "badge_level": config.level.value,
            "name": config.name,
            "icon": config.icon,
            "color": config.color,
            "glow_effect": config.glow_effect,
            "description": config.description,
            "trust_indicators": self._get_trust_indicators(badge_level),
        }
    
    def get_badge_benefits(self, driver_id: str) -> Dict[str, any]:
        """
        Get badge benefits for driver (internal use only).
        
        Returns commission rate, priority dispatch, etc.
        
        Args:
            driver_id: Driver identifier
            
        Returns:
            Badge benefits (for internal use)
        """
        # Get badge from Redis
        if self.redis:
            badge_level_str = self.redis.get(f"driver:badge:{driver_id}")
            if badge_level_str:
                badge_level = BadgeLevel(badge_level_str.decode() if isinstance(badge_level_str, bytes) else badge_level_str)
            else:
                badge_level = BadgeLevel.STANDARD
        else:
            badge_level = BadgeLevel.STANDARD
        
        config = BADGE_CONFIGS[badge_level]
        
        return {
            "badge_level": config.level.value,
            "commission_rate": config.commission_rate,
            "priority_dispatch": config.priority_dispatch,
            "premium_support": config.premium_support,
            "visibility_boost": config.visibility_boost,
        }
    
    def _get_trust_indicators(self, badge_level: BadgeLevel) -> List[str]:
        """
        Get customer-facing trust indicators for badge level.
        
        Returns:
            List of trust indicators to display
        """
        indicators = {
            BadgeLevel.GOLD: [
                "✓ Top-rated driver",
                "✓ Exceptional safety record",
                "✓ 1000+ safe rides completed",
                "✓ Consistently excellent reviews",
            ],
            BadgeLevel.SILVER: [
                "✓ Highly-rated driver",
                "✓ Excellent safety record",
                "✓ 500+ safe rides completed",
            ],
            BadgeLevel.BRONZE: [
                "✓ Rated driver",
                "✓ Good safety record",
                "✓ 200+ rides completed",
            ],
            BadgeLevel.STANDARD: [
                "✓ Verified driver",
                "✓ Background checked",
            ],
            BadgeLevel.PROBATION: [
                "⚠ Under performance review",
            ],
        }
        
        return indicators.get(badge_level, [])
    
    def should_promote_driver(self, driver_id: str, candidate_drivers: List[str]) -> bool:
        """
        Determine if driver should be promoted in customer search results.
        
        Gold/Silver drivers get priority placement.
        
        Args:
            driver_id: Driver to check
            candidate_drivers: List of all candidate drivers
            
        Returns:
            True if driver should be promoted
        """
        benefits = self.get_badge_benefits(driver_id)
        
        # Promote if Gold or Silver
        return benefits["badge_level"] in [BadgeLevel.GOLD.value, BadgeLevel.SILVER.value]


# Module-level instance
_badge_system = BadgeSystem()


def get_driver_badge_display(driver_id: str) -> Dict[str, any]:
    """
    Get badge for customer display.
    
    Returns customer-safe badge information (no commission rates).
    """
    return _badge_system.get_badge_for_customer_display(driver_id)


def get_driver_commission_rate(driver_id: str) -> float:
    """
    Get commission rate based on driver's badge.
    
    Internal use only - never expose to customers.
    
    Returns:
        Commission rate (0.0 to 25.0)
    """
    benefits = _badge_system.get_badge_benefits(driver_id)
    return benefits["commission_rate"]


def should_prioritize_driver(driver_id: str) -> bool:
    """
    Check if driver should get priority dispatch.
    
    Returns:
        True for Gold/Silver drivers
    """
    benefits = _badge_system.get_badge_benefits(driver_id)
    return benefits["priority_dispatch"]

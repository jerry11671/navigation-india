"""
Certification-Based Privileges System

Dynamically adapts driver privileges based on:
1. Certification tier (Basic, Professional, Elite)
2. Certification score (quiz average)
3. Certification validity (6 months)
4. Days until expiry

This system integrates with:
- Driver Assignment Engine (ride matching priority)
- Incentive Engine (bonus multipliers)
- Ride Categories (premium ride access)
- Support System (priority support)
"""

import json
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field

from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider


class CertificationTier(str, Enum):
    NONE = "none"
    BASIC = "certified_driver"
    PROFESSIONAL = "professional_driver"
    ELITE = "elite_driver"


class PrivilegeStatus(str, Enum):
    ACTIVE = "active"
    EXPIRING_SOON = "expiring_soon"  # < 30 days
    EXPIRED = "expired"
    SUSPENDED = "suspended"


@dataclass
class CertificationPrivileges:
    """Driver's current certification-based privileges"""
    driver_id: str
    tier: CertificationTier
    status: PrivilegeStatus
    
    # Core metrics
    certification_score: float  # Quiz average (0-100)
    days_until_expiry: int
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    
    # Ride Matching Privileges
    priority_boost: float = 0.0  # Added to driver score (0-0.3)
    search_radius_bonus_km: float = 0.0  # Extended visibility
    premium_rides_enabled: bool = False
    corporate_rides_enabled: bool = False
    airport_priority: bool = False
    outstation_enabled: bool = False
    
    # Incentive Privileges
    incentive_multiplier: float = 1.0  # 1.0 = 100%, 1.2 = 120%
    surge_bonus_percent: float = 0.0  # Extra % during surge
    referral_bonus_multiplier: float = 1.0
    
    # Support Privileges
    support_priority: int = 3  # 1=highest, 5=lowest
    dedicated_support_line: bool = False
    
    # Display Privileges
    badge_type: str = "none"
    badge_color: str = "#666666"
    profile_highlight: bool = False
    leaderboard_eligible: bool = False
    
    # Restrictions (for expired/expiring)
    ride_limit_per_day: Optional[int] = None
    restricted_categories: List[str] = field(default_factory=list)


# Privilege configurations by tier
TIER_PRIVILEGES = {
    CertificationTier.NONE: {
        "priority_boost": 0.0,
        "search_radius_bonus_km": 0.0,
        "premium_rides_enabled": False,
        "corporate_rides_enabled": False,
        "airport_priority": False,
        "outstation_enabled": False,
        "incentive_multiplier": 1.0,
        "surge_bonus_percent": 0.0,
        "referral_bonus_multiplier": 1.0,
        "support_priority": 5,
        "dedicated_support_line": False,
        "badge_type": "none",
        "badge_color": "#666666",
        "profile_highlight": False,
        "leaderboard_eligible": False,
    },
    CertificationTier.BASIC: {
        "priority_boost": 0.05,  # 5% boost in matching score
        "search_radius_bonus_km": 0.5,
        "premium_rides_enabled": False,
        "corporate_rides_enabled": False,
        "airport_priority": False,
        "outstation_enabled": True,
        "incentive_multiplier": 1.05,  # 5% bonus on incentives
        "surge_bonus_percent": 2.0,  # Extra 2% during surge
        "referral_bonus_multiplier": 1.1,
        "support_priority": 3,
        "dedicated_support_line": False,
        "badge_type": "certified",
        "badge_color": "#00FFD1",  # Navigate accent
        "profile_highlight": False,
        "leaderboard_eligible": True,
    },
    CertificationTier.PROFESSIONAL: {
        "priority_boost": 0.15,  # 15% boost
        "search_radius_bonus_km": 1.0,
        "premium_rides_enabled": True,
        "corporate_rides_enabled": True,
        "airport_priority": False,
        "outstation_enabled": True,
        "incentive_multiplier": 1.10,  # 10% bonus
        "surge_bonus_percent": 5.0,
        "referral_bonus_multiplier": 1.25,
        "support_priority": 2,
        "dedicated_support_line": False,
        "badge_type": "professional",
        "badge_color": "#FFD700",  # Gold
        "profile_highlight": True,
        "leaderboard_eligible": True,
    },
    CertificationTier.ELITE: {
        "priority_boost": 0.25,  # 25% boost - significant advantage
        "search_radius_bonus_km": 2.0,
        "premium_rides_enabled": True,
        "corporate_rides_enabled": True,
        "airport_priority": True,
        "outstation_enabled": True,
        "incentive_multiplier": 1.20,  # 20% bonus
        "surge_bonus_percent": 10.0,
        "referral_bonus_multiplier": 1.5,
        "support_priority": 1,  # Highest priority
        "dedicated_support_line": True,
        "badge_type": "elite",
        "badge_color": "#E5E4E2",  # Platinum
        "profile_highlight": True,
        "leaderboard_eligible": True,
    },
}

# Score-based bonuses (on top of tier privileges)
SCORE_BONUSES = {
    # score_threshold: {bonus_type: bonus_value}
    90: {
        "priority_boost_extra": 0.05,
        "incentive_multiplier_extra": 0.02,
        "badge_suffix": "_gold",
    },
    95: {
        "priority_boost_extra": 0.08,
        "incentive_multiplier_extra": 0.05,
        "badge_suffix": "_platinum",
    },
    100: {
        "priority_boost_extra": 0.10,
        "incentive_multiplier_extra": 0.08,
        "badge_suffix": "_diamond",
    },
}

# Expiry-based restrictions
EXPIRY_RESTRICTIONS = {
    # days_remaining: restrictions
    30: {
        "warning_level": "reminder",
        "ride_limit_per_day": None,
        "restricted_categories": [],
    },
    15: {
        "warning_level": "urgent",
        "ride_limit_per_day": None,
        "restricted_categories": ["premium", "corporate"],
    },
    7: {
        "warning_level": "critical",
        "ride_limit_per_day": 20,
        "restricted_categories": ["premium", "corporate", "airport"],
    },
    3: {
        "warning_level": "final",
        "ride_limit_per_day": 10,
        "restricted_categories": ["premium", "corporate", "airport", "outstation"],
    },
    0: {
        "warning_level": "expired",
        "ride_limit_per_day": 5,
        "restricted_categories": ["premium", "corporate", "airport", "outstation", "surge"],
    },
}


class CertificationPrivilegesEngine:
    """
    Engine for calculating and managing certification-based privileges.
    
    Integrates with:
    - Training Engine (certification status)
    - Driver Assignment Engine (ride matching)
    - Treasurer (incentive calculations)
    """
    
    REDIS_KEY_PRIVILEGES = "driver:privileges:{driver_id}"
    REDIS_TTL_SECONDS = 300  # 5 minutes cache
    
    def __init__(self, service_name: str = "training"):
        self._service_name = service_name
    
    async def get_driver_privileges(self, driver_id: str) -> CertificationPrivileges:
        """
        Get driver's current certification-based privileges.
        
        Called by:
        - Driver Assignment Engine (for matching score boost)
        - Ride Category Filter (for premium/corporate access)
        - Incentive Calculator (for bonus multipliers)
        """
        redis = get_redis()
        
        # Check cache
        cache_key = self.REDIS_KEY_PRIVILEGES.format(driver_id=driver_id)
        cached = redis.get(cache_key)
        if cached:
            try:
                data = json.loads(cached)
                return CertificationPrivileges(**data)
            except Exception:
                pass
        
        # Calculate fresh privileges
        privileges = await self._calculate_privileges(driver_id)
        
        # Cache result
        try:
            redis.setex(
                cache_key,
                self.REDIS_TTL_SECONDS,
                json.dumps(self._privileges_to_dict(privileges))
            )
        except Exception:
            pass
        
        return privileges
    
    async def _calculate_privileges(self, driver_id: str) -> CertificationPrivileges:
        """Calculate privileges based on certification status"""
        provider = get_resource_provider()
        
        with provider.get_postgres_connection(self._service_name) as conn:
            with conn.cursor() as cur:
                # Get latest certification
                cur.execute("""
                    SELECT 
                        dc.id,
                        dc.status,
                        dc.cycle_end_date,
                        dc.completed_at,
                        dc.total_progress_percent,
                        dc.total_quiz_score_percent,
                        dc.certification_tier
                    FROM driver_certifications dc
                    WHERE dc.driver_id = %s
                    ORDER BY dc.cycle_start_date DESC
                    LIMIT 1
                """, (driver_id,))
                cert_row = cur.fetchone()
                
                if not cert_row:
                    # No certification - return base privileges
                    return self._create_base_privileges(driver_id)
                
                cert_id = cert_row[0]
                status = cert_row[1]
                cycle_end = cert_row[2]
                completed_at = cert_row[3]
                progress = float(cert_row[4] or 0)
                quiz_score = float(cert_row[5]) if cert_row[5] else 0
                tier_str = cert_row[6] or "none"
                
                # Determine tier
                tier = self._determine_tier(status, progress, quiz_score, tier_str)
                
                # Calculate days until expiry
                now = datetime.utcnow()
                days_until_expiry = (cycle_end - now).days if cycle_end else 0
                
                # Determine privilege status
                priv_status = self._determine_privilege_status(
                    status, days_until_expiry, progress
                )
                
                # Build privileges
                return self._build_privileges(
                    driver_id=driver_id,
                    tier=tier,
                    status=priv_status,
                    quiz_score=quiz_score,
                    days_until_expiry=days_until_expiry,
                    completed_at=completed_at,
                    expires_at=cycle_end,
                )
    
    def _determine_tier(
        self, status: str, progress: float, quiz_score: float, stored_tier: str
    ) -> CertificationTier:
        """Determine certification tier based on completion and score"""
        if status != "completed" or progress < 100:
            return CertificationTier.NONE
        
        # Use stored tier if available
        if stored_tier and stored_tier != "none":
            try:
                return CertificationTier(stored_tier)
            except ValueError:
                pass
        
        # Calculate tier based on score
        if quiz_score >= 80:
            return CertificationTier.ELITE
        elif quiz_score >= 75:
            return CertificationTier.PROFESSIONAL
        elif quiz_score >= 70:
            return CertificationTier.BASIC
        
        return CertificationTier.NONE
    
    def _determine_privilege_status(
        self, cert_status: str, days_until_expiry: int, progress: float
    ) -> PrivilegeStatus:
        """Determine privilege status based on certification state"""
        if cert_status == "suspended":
            return PrivilegeStatus.SUSPENDED
        
        if days_until_expiry <= 0:
            return PrivilegeStatus.EXPIRED
        
        if days_until_expiry <= 30:
            return PrivilegeStatus.EXPIRING_SOON
        
        if cert_status == "completed" and progress >= 100:
            return PrivilegeStatus.ACTIVE
        
        return PrivilegeStatus.EXPIRED
    
    def _build_privileges(
        self,
        driver_id: str,
        tier: CertificationTier,
        status: PrivilegeStatus,
        quiz_score: float,
        days_until_expiry: int,
        completed_at: Optional[datetime],
        expires_at: Optional[datetime],
    ) -> CertificationPrivileges:
        """Build complete privileges object"""
        # Get base tier privileges
        base = TIER_PRIVILEGES.get(tier, TIER_PRIVILEGES[CertificationTier.NONE])
        
        # Apply score bonuses
        score_bonus = self._get_score_bonus(quiz_score)
        
        # Apply expiry restrictions
        restrictions = self._get_expiry_restrictions(days_until_expiry, status)
        
        # Calculate final values
        priority_boost = base["priority_boost"] + score_bonus.get("priority_boost_extra", 0)
        incentive_multiplier = base["incentive_multiplier"] + score_bonus.get("incentive_multiplier_extra", 0)
        
        # Apply status-based modifications
        if status == PrivilegeStatus.EXPIRED:
            priority_boost = 0
            incentive_multiplier = 0.9  # 10% penalty
        elif status == PrivilegeStatus.EXPIRING_SOON:
            priority_boost *= 0.5  # Reduced boost
        
        badge_type = base["badge_type"]
        if score_bonus.get("badge_suffix"):
            badge_type += score_bonus["badge_suffix"]
        
        return CertificationPrivileges(
            driver_id=driver_id,
            tier=tier,
            status=status,
            certification_score=quiz_score,
            days_until_expiry=days_until_expiry,
            completed_at=completed_at,
            expires_at=expires_at,
            
            # Ride matching
            priority_boost=priority_boost,
            search_radius_bonus_km=base["search_radius_bonus_km"],
            premium_rides_enabled=base["premium_rides_enabled"] and tier != CertificationTier.NONE,
            corporate_rides_enabled=base["corporate_rides_enabled"] and tier != CertificationTier.NONE,
            airport_priority=base["airport_priority"],
            outstation_enabled=base["outstation_enabled"],
            
            # Incentives
            incentive_multiplier=incentive_multiplier,
            surge_bonus_percent=base["surge_bonus_percent"],
            referral_bonus_multiplier=base["referral_bonus_multiplier"],
            
            # Support
            support_priority=base["support_priority"],
            dedicated_support_line=base["dedicated_support_line"],
            
            # Display
            badge_type=badge_type,
            badge_color=base["badge_color"],
            profile_highlight=base["profile_highlight"],
            leaderboard_eligible=base["leaderboard_eligible"],
            
            # Restrictions
            ride_limit_per_day=restrictions.get("ride_limit_per_day"),
            restricted_categories=restrictions.get("restricted_categories", []),
        )
    
    def _get_score_bonus(self, quiz_score: float) -> Dict[str, Any]:
        """Get bonus based on quiz score"""
        bonus = {}
        for threshold, bonuses in sorted(SCORE_BONUSES.items()):
            if quiz_score >= threshold:
                bonus = bonuses
        return bonus
    
    def _get_expiry_restrictions(
        self, days_until_expiry: int, status: PrivilegeStatus
    ) -> Dict[str, Any]:
        """Get restrictions based on days until expiry"""
        if status == PrivilegeStatus.ACTIVE and days_until_expiry > 30:
            return {"ride_limit_per_day": None, "restricted_categories": []}
        
        for threshold, restrictions in sorted(EXPIRY_RESTRICTIONS.items(), reverse=True):
            if days_until_expiry <= threshold:
                return restrictions
        
        return {"ride_limit_per_day": None, "restricted_categories": []}
    
    def _create_base_privileges(self, driver_id: str) -> CertificationPrivileges:
        """Create base privileges for uncertified driver"""
        base = TIER_PRIVILEGES[CertificationTier.NONE]
        return CertificationPrivileges(
            driver_id=driver_id,
            tier=CertificationTier.NONE,
            status=PrivilegeStatus.EXPIRED,
            certification_score=0,
            days_until_expiry=0,
            **base,
        )
    
    def _privileges_to_dict(self, priv: CertificationPrivileges) -> Dict[str, Any]:
        """Convert privileges to dictionary for caching"""
        return {
            "driver_id": priv.driver_id,
            "tier": priv.tier.value,
            "status": priv.status.value,
            "certification_score": priv.certification_score,
            "days_until_expiry": priv.days_until_expiry,
            "completed_at": str(priv.completed_at) if priv.completed_at else None,
            "expires_at": str(priv.expires_at) if priv.expires_at else None,
            "priority_boost": priv.priority_boost,
            "search_radius_bonus_km": priv.search_radius_bonus_km,
            "premium_rides_enabled": priv.premium_rides_enabled,
            "corporate_rides_enabled": priv.corporate_rides_enabled,
            "airport_priority": priv.airport_priority,
            "outstation_enabled": priv.outstation_enabled,
            "incentive_multiplier": priv.incentive_multiplier,
            "surge_bonus_percent": priv.surge_bonus_percent,
            "referral_bonus_multiplier": priv.referral_bonus_multiplier,
            "support_priority": priv.support_priority,
            "dedicated_support_line": priv.dedicated_support_line,
            "badge_type": priv.badge_type,
            "badge_color": priv.badge_color,
            "profile_highlight": priv.profile_highlight,
            "leaderboard_eligible": priv.leaderboard_eligible,
            "ride_limit_per_day": priv.ride_limit_per_day,
            "restricted_categories": priv.restricted_categories,
        }
    
    # =========================================================================
    # Integration Methods (called by other services)
    # =========================================================================
    
    async def get_matching_score_boost(self, driver_id: str) -> float:
        """
        Get score boost for driver assignment algorithm.
        Called by DriverAssignmentEngine._calculate_driver_score()
        """
        priv = await self.get_driver_privileges(driver_id)
        return priv.priority_boost
    
    async def get_incentive_multiplier(self, driver_id: str) -> float:
        """
        Get incentive multiplier for earnings calculation.
        Called by Treasurer incentive calculations.
        """
        priv = await self.get_driver_privileges(driver_id)
        return priv.incentive_multiplier
    
    async def can_accept_ride_category(
        self, driver_id: str, category: str
    ) -> Tuple[bool, str]:
        """
        Check if driver can accept a specific ride category.
        
        Categories: standard, premium, corporate, airport, outstation, surge
        """
        priv = await self.get_driver_privileges(driver_id)
        
        # Check restrictions
        if category in priv.restricted_categories:
            return False, f"Category '{category}' restricted. Renew certification to unlock."
        
        # Check specific category requirements
        if category == "premium" and not priv.premium_rides_enabled:
            return False, "Professional certification required for premium rides."
        
        if category == "corporate" and not priv.corporate_rides_enabled:
            return False, "Professional certification required for corporate rides."
        
        if category == "airport" and not priv.airport_priority:
            return False, "Elite certification required for airport priority."
        
        if category == "outstation" and not priv.outstation_enabled:
            return False, "Basic certification required for outstation rides."
        
        return True, "Eligible"
    
    async def check_daily_ride_limit(self, driver_id: str, rides_today: int) -> Tuple[bool, str]:
        """
        Check if driver has exceeded daily ride limit (for expiring certifications).
        """
        priv = await self.get_driver_privileges(driver_id)
        
        if priv.ride_limit_per_day is None:
            return True, "No limit"
        
        if rides_today >= priv.ride_limit_per_day:
            return False, f"Daily limit of {priv.ride_limit_per_day} rides reached. Renew certification for unlimited rides."
        
        remaining = priv.ride_limit_per_day - rides_today
        return True, f"{remaining} rides remaining today"


# Convenience function for tuple return
from typing import Tuple

def Tuple(*args):
    return tuple

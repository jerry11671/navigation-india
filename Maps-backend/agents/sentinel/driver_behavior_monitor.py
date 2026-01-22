"""
Driver Behavior Monitoring System

Tracks driving patterns, speed compliance, and safety metrics to award monthly badges.
Promotes safe drivers to customers through badge system.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple


class BadgeLevel(str, Enum):
    GOLD = "gold"
    SILVER = "silver"
    BRONZE = "bronze"
    STANDARD = "standard"
    PROBATION = "probation"


class ViolationType(str, Enum):
    OVERSPEEDING = "overspeeding"
    HARSH_BRAKING = "harsh_braking"
    HARSH_ACCELERATION = "harsh_acceleration"
    HARSH_CORNERING = "harsh_cornering"
    PHONE_USAGE = "phone_usage"
    NIGHT_DRIVING_FATIGUE = "night_driving_fatigue"
    CONTINUOUS_DRIVING = "continuous_driving"


@dataclass
class DrivingTelemetry:
    """Real-time driving telemetry data from mobile app GPS."""
    driver_id: str
    ride_id: str
    timestamp: float
    latitude: float
    longitude: float
    speed_kmh: float
    acceleration_mps2: float
    heading_degrees: float
    accuracy_meters: float


@dataclass
class BehaviorViolation:
    """Detected behavior violation."""
    violation_type: ViolationType
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    timestamp: float
    location: Dict[str, float]
    details: Dict[str, any]
    points_deducted: int


@dataclass
class BehaviorScore:
    """Driver behavior score components."""
    speed_compliance_score: float  # 0-100
    smooth_driving_score: float  # 0-100 (braking, acceleration, cornering)
    safety_score: float  # 0-100
    customer_rating_score: float  # 0-100
    punctuality_score: float  # 0-100
    overall_score: float  # 0-100 (weighted average)
    badge_level: BadgeLevel
    violations_count: int
    total_rides: int
    calculation_period: str


class DriverBehaviorMonitor:
    """
    Monitors driver behavior and awards monthly badges.
    
    Scoring Factors:
    1. Speed Compliance (30%): Adherence to speed limits
    2. Smooth Driving (25%): Braking, acceleration, cornering
    3. Safety (20%): Violations, incidents, complaints
    4. Customer Rating (15%): Average rating from riders
    5. Punctuality (10%): On-time pickups, completion rate
    
    Badge Levels:
    - Gold: 90-100 score (Top 10% drivers)
    - Silver: 80-89 score (Top 30% drivers)
    - Bronze: 70-79 score (Top 50% drivers)
    - Standard: 60-69 score
    - Probation: <60 score (requires improvement)
    """
    
    # Speed limit thresholds (km/h)
    SPEED_LIMITS = {
        "residential": 40,
        "city": 60,
        "highway": 80,
        "expressway": 100,
    }
    
    # Violation severity thresholds
    OVERSPEEDING_THRESHOLDS = {
        "LOW": 10,  # 10 km/h over limit
        "MEDIUM": 20,  # 20 km/h over limit
        "HIGH": 30,  # 30 km/h over limit
        "CRITICAL": 40,  # 40 km/h over limit
    }
    
    # Points deduction per violation
    VIOLATION_POINTS = {
        ViolationType.OVERSPEEDING: {"LOW": 2, "MEDIUM": 5, "HIGH": 10, "CRITICAL": 20},
        ViolationType.HARSH_BRAKING: {"LOW": 1, "MEDIUM": 3, "HIGH": 5, "CRITICAL": 10},
        ViolationType.HARSH_ACCELERATION: {"LOW": 1, "MEDIUM": 3, "HIGH": 5, "CRITICAL": 10},
        ViolationType.HARSH_CORNERING: {"LOW": 1, "MEDIUM": 3, "HIGH": 5, "CRITICAL": 10},
        ViolationType.PHONE_USAGE: {"LOW": 5, "MEDIUM": 10, "HIGH": 15, "CRITICAL": 25},
        ViolationType.NIGHT_DRIVING_FATIGUE: {"LOW": 3, "MEDIUM": 7, "HIGH": 12, "CRITICAL": 20},
        ViolationType.CONTINUOUS_DRIVING: {"LOW": 2, "MEDIUM": 5, "HIGH": 10, "CRITICAL": 15},
    }
    
    # Badge thresholds
    BADGE_THRESHOLDS = {
        BadgeLevel.GOLD: 90.0,
        BadgeLevel.SILVER: 80.0,
        BadgeLevel.BRONZE: 70.0,
        BadgeLevel.STANDARD: 60.0,
        BadgeLevel.PROBATION: 0.0,
    }
    
    def __init__(self, redis_client=None, db_session=None):
        self.redis = redis_client
        self.db = db_session
    
    def analyze_telemetry(
        self,
        telemetry_data: List[DrivingTelemetry],
        zone_type: str = "city",
    ) -> Tuple[List[BehaviorViolation], float]:
        """
        Analyze driving telemetry for violations.
        
        Args:
            telemetry_data: List of GPS telemetry points
            zone_type: residential, city, highway, expressway
            
        Returns:
            (violations, speed_compliance_score)
        """
        violations = []
        speed_limit = self.SPEED_LIMITS.get(zone_type, 60)
        
        total_points = len(telemetry_data)
        compliant_points = 0
        
        for i, point in enumerate(telemetry_data):
            # Check speed compliance
            if point.speed_kmh > speed_limit:
                excess_speed = point.speed_kmh - speed_limit
                severity = self._determine_severity(excess_speed, self.OVERSPEEDING_THRESHOLDS)
                
                violation = BehaviorViolation(
                    violation_type=ViolationType.OVERSPEEDING,
                    severity=severity,
                    timestamp=point.timestamp,
                    location={"lat": point.latitude, "lng": point.longitude},
                    details={
                        "speed_kmh": point.speed_kmh,
                        "speed_limit": speed_limit,
                        "excess_speed": excess_speed,
                        "zone_type": zone_type,
                    },
                    points_deducted=self.VIOLATION_POINTS[ViolationType.OVERSPEEDING][severity],
                )
                violations.append(violation)
            else:
                compliant_points += 1
            
            # Check harsh braking (if next point shows sudden deceleration)
            if i < len(telemetry_data) - 1:
                next_point = telemetry_data[i + 1]
                time_diff = next_point.timestamp - point.timestamp
                
                if time_diff > 0:
                    deceleration = (point.speed_kmh - next_point.speed_kmh) / time_diff
                    
                    # Harsh braking threshold: >8 m/s² deceleration
                    if deceleration > 8.0:
                        severity = "HIGH" if deceleration > 12 else "MEDIUM" if deceleration > 10 else "LOW"
                        
                        violation = BehaviorViolation(
                            violation_type=ViolationType.HARSH_BRAKING,
                            severity=severity,
                            timestamp=point.timestamp,
                            location={"lat": point.latitude, "lng": point.longitude},
                            details={"deceleration_mps2": deceleration},
                            points_deducted=self.VIOLATION_POINTS[ViolationType.HARSH_BRAKING][severity],
                        )
                        violations.append(violation)
            
            # Check harsh acceleration
            if point.acceleration_mps2 > 4.0:
                severity = "HIGH" if point.acceleration_mps2 > 6 else "MEDIUM" if point.acceleration_mps2 > 5 else "LOW"
                
                violation = BehaviorViolation(
                    violation_type=ViolationType.HARSH_ACCELERATION,
                    severity=severity,
                    timestamp=point.timestamp,
                    location={"lat": point.latitude, "lng": point.longitude},
                    details={"acceleration_mps2": point.acceleration_mps2},
                    points_deducted=self.VIOLATION_POINTS[ViolationType.HARSH_ACCELERATION][severity],
                )
                violations.append(violation)
        
        # Calculate speed compliance score
        speed_compliance_score = (compliant_points / total_points * 100) if total_points > 0 else 100.0
        
        return violations, speed_compliance_score
    
    def calculate_behavior_score(
        self,
        driver_id: str,
        period_days: int = 30,
    ) -> BehaviorScore:
        """
        Calculate comprehensive behavior score for driver.
        
        Args:
            driver_id: Driver identifier
            period_days: Calculation period (default 30 days)
            
        Returns:
            BehaviorScore with all components and badge level
        """
        # In production, fetch from database
        # For now, using Redis to get metrics
        
        # 1. Speed Compliance Score (30% weight)
        speed_compliance = self._get_speed_compliance_score(driver_id, period_days)
        
        # 2. Smooth Driving Score (25% weight)
        smooth_driving = self._get_smooth_driving_score(driver_id, period_days)
        
        # 3. Safety Score (20% weight)
        safety = self._get_safety_score(driver_id, period_days)
        
        # 4. Customer Rating Score (15% weight)
        customer_rating = self._get_customer_rating_score(driver_id, period_days)
        
        # 5. Punctuality Score (10% weight)
        punctuality = self._get_punctuality_score(driver_id, period_days)
        
        # Calculate weighted overall score
        overall_score = (
            speed_compliance * 0.30 +
            smooth_driving * 0.25 +
            safety * 0.20 +
            customer_rating * 0.15 +
            punctuality * 0.10
        )
        
        # Determine badge level
        badge_level = self._determine_badge_level(overall_score)
        
        # Get violation count
        violations_count = self._get_violations_count(driver_id, period_days)
        total_rides = self._get_total_rides(driver_id, period_days)
        
        return BehaviorScore(
            speed_compliance_score=round(speed_compliance, 2),
            smooth_driving_score=round(smooth_driving, 2),
            safety_score=round(safety, 2),
            customer_rating_score=round(customer_rating, 2),
            punctuality_score=round(punctuality, 2),
            overall_score=round(overall_score, 2),
            badge_level=badge_level,
            violations_count=violations_count,
            total_rides=total_rides,
            calculation_period=f"last_{period_days}_days",
        )
    
    def award_monthly_badges(self) -> Dict[str, any]:
        """
        Award monthly badges to all drivers based on behavior scores.
        
        Called on 1st of every month.
        
        Returns:
            Summary of badges awarded
        """
        print("🏆 Awarding monthly driver badges...")
        
        # Get all active drivers
        # In production, query from database
        # For now, placeholder
        
        badge_distribution = {
            BadgeLevel.GOLD: 0,
            BadgeLevel.SILVER: 0,
            BadgeLevel.BRONZE: 0,
            BadgeLevel.STANDARD: 0,
            BadgeLevel.PROBATION: 0,
        }
        
        # Calculate scores for all drivers
        # Award badges
        # Store in Redis for real-time access
        
        # Example: Store badge in Redis
        # self.redis.set(f"driver:badge:{driver_id}", badge_level.value, ex=2592000)  # 30 days
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_drivers_evaluated": 0,
            "badge_distribution": {k.value: v for k, v in badge_distribution.items()},
            "gold_drivers": badge_distribution[BadgeLevel.GOLD],
            "silver_drivers": badge_distribution[BadgeLevel.SILVER],
            "bronze_drivers": badge_distribution[BadgeLevel.BRONZE],
        }
    
    def _get_speed_compliance_score(self, driver_id: str, period_days: int) -> float:
        """
        Calculate speed compliance score from telemetry data.
        
        Returns: 0-100 score
        """
        # In production:
        # 1. Query telemetry data from database
        # 2. Analyze speed vs speed limits
        # 3. Calculate compliance percentage
        
        # Placeholder: Return mock score
        return 85.0
    
    def _get_smooth_driving_score(self, driver_id: str, period_days: int) -> float:
        """
        Calculate smooth driving score (braking, acceleration, cornering).
        
        Returns: 0-100 score
        """
        # In production:
        # 1. Analyze acceleration/deceleration patterns
        # 2. Detect harsh braking events
        # 3. Detect harsh cornering
        # 4. Calculate smoothness score
        
        # Placeholder
        return 80.0
    
    def _get_safety_score(self, driver_id: str, period_days: int) -> float:
        """
        Calculate safety score (violations, incidents, complaints).
        
        Returns: 0-100 score
        """
        # In production:
        # 1. Count safety violations
        # 2. Count customer safety complaints
        # 3. Check incident history
        # 4. Calculate safety score
        
        # Placeholder
        return 90.0
    
    def _get_customer_rating_score(self, driver_id: str, period_days: int) -> float:
        """
        Calculate customer rating score.
        
        Returns: 0-100 score (rating * 20, so 5.0 = 100)
        """
        # In production:
        # 1. Get average rating from last 30 days
        # 2. Convert to 0-100 scale
        
        # Placeholder: 4.5 rating = 90 score
        return 90.0
    
    def _get_punctuality_score(self, driver_id: str, period_days: int) -> float:
        """
        Calculate punctuality score (on-time pickups, completion rate).
        
        Returns: 0-100 score
        """
        # In production:
        # 1. Calculate on-time pickup percentage
        # 2. Calculate trip completion rate
        # 3. Calculate average delay time
        
        # Placeholder
        return 85.0
    
    def _determine_badge_level(self, overall_score: float) -> BadgeLevel:
        """Determine badge level from overall score."""
        if overall_score >= self.BADGE_THRESHOLDS[BadgeLevel.GOLD]:
            return BadgeLevel.GOLD
        elif overall_score >= self.BADGE_THRESHOLDS[BadgeLevel.SILVER]:
            return BadgeLevel.SILVER
        elif overall_score >= self.BADGE_THRESHOLDS[BadgeLevel.BRONZE]:
            return BadgeLevel.BRONZE
        elif overall_score >= self.BADGE_THRESHOLDS[BadgeLevel.STANDARD]:
            return BadgeLevel.STANDARD
        else:
            return BadgeLevel.PROBATION
    
    def _determine_severity(self, value: float, thresholds: Dict[str, float]) -> str:
        """Determine severity level based on thresholds."""
        if value >= thresholds["CRITICAL"]:
            return "CRITICAL"
        elif value >= thresholds["HIGH"]:
            return "HIGH"
        elif value >= thresholds["MEDIUM"]:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _get_violations_count(self, driver_id: str, period_days: int) -> int:
        """Get total violations count."""
        # In production: Query from database
        return 0
    
    def _get_total_rides(self, driver_id: str, period_days: int) -> int:
        """Get total rides completed."""
        # In production: Query from database
        return 0
    
    def get_driver_badge(self, driver_id: str) -> Dict[str, any]:
        """
        Get current badge for driver (for customer display).
        
        Returns:
            Badge information with display properties
        """
        # In production: Get from Redis cache
        # For now, calculate on-the-fly
        
        score = self.calculate_behavior_score(driver_id)
        
        badge_display = {
            BadgeLevel.GOLD: {
                "name": "Gold Star Driver",
                "icon": "⭐",
                "color": "#FFD700",
                "glow": True,
                "description": "Top 10% - Exceptional safety and service",
                "benefits": "0% commission, priority dispatch, premium support",
            },
            BadgeLevel.SILVER: {
                "name": "Silver Shield Driver",
                "icon": "🛡️",
                "color": "#C0C0C0",
                "glow": True,
                "description": "Top 30% - Excellent safety record",
                "benefits": "10% commission, priority matching",
            },
            BadgeLevel.BRONZE: {
                "name": "Bronze Badge Driver",
                "icon": "🥉",
                "color": "#CD7F32",
                "glow": False,
                "description": "Top 50% - Good safety standards",
                "benefits": "15% commission, standard support",
            },
            BadgeLevel.STANDARD: {
                "name": "Verified Driver",
                "icon": "✓",
                "color": "#6C757D",
                "glow": False,
                "description": "Meets safety standards",
                "benefits": "20% commission",
            },
            BadgeLevel.PROBATION: {
                "name": "Probation",
                "icon": "⚠️",
                "color": "#DC3545",
                "glow": False,
                "description": "Improvement required",
                "benefits": "25% commission, mandatory training",
            },
        }
        
        return {
            "driver_id": driver_id,
            "badge_level": score.badge_level.value,
            "overall_score": score.overall_score,
            "display": badge_display[score.badge_level],
            "valid_until": self._get_badge_expiry(),
            "scores": {
                "speed_compliance": score.speed_compliance_score,
                "smooth_driving": score.smooth_driving_score,
                "safety": score.safety_score,
                "customer_rating": score.customer_rating_score,
                "punctuality": score.punctuality_score,
            },
        }
    
    def _get_badge_expiry(self) -> str:
        """Get badge expiry date (end of current month)."""
        now = datetime.utcnow()
        # Last day of current month
        if now.month == 12:
            expiry = datetime(now.year + 1, 1, 1) - timedelta(days=1)
        else:
            expiry = datetime(now.year, now.month + 1, 1) - timedelta(days=1)
        
        return expiry.isoformat()


# Module-level instance
_behavior_monitor = DriverBehaviorMonitor()


def calculate_driver_behavior_score(driver_id: str) -> BehaviorScore:
    """
    Module-level function to calculate driver behavior score.
    
    Returns:
        BehaviorScore with badge level
    """
    return _behavior_monitor.calculate_behavior_score(driver_id)


def get_driver_badge_for_display(driver_id: str) -> Dict[str, any]:
    """
    Module-level function to get driver badge for customer display.
    
    Returns:
        Badge information with display properties
    """
    return _behavior_monitor.get_driver_badge(driver_id)

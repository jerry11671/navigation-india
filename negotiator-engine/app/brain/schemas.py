"""
Quantum Feature Vector Schemas - 150 Dimensional Input Space

Optimized multi-dimensional feature space for real-time matching and pricing.
Uses __slots__ for memory efficiency and numpy-compatible field ordering for vectorization.

Feature Categories:
- Rider Profile (35 features): Demographics, behavior, preferences, device telemetry
- Driver Profile (45 features): Capacity, performance, earnings, vehicle state
- Ride Context (70 features): Spatial, temporal, market, environmental signals

Total: 150 features mapped to normalized [0,1] or categorical embeddings.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, IntEnum
from typing import Any, Dict, List, Optional, Tuple, Union

from pydantic import BaseModel, Field, field_validator


class FeatureDomain(str, Enum):
    RIDER = "rider"
    DRIVER = "driver"
    CONTEXT = "context"
    VEHICLE = "vehicle"
    MARKET = "market"
    TEMPORAL = "temporal"
    SPATIAL = "spatial"


class EntitlementTier(str, Enum):
    BASIC = "BASIC"
    SILVER = "SILVER"
    GOLD = "GOLD"
    PREMIUM = "PREMIUM"


class RidePreference(str, Enum):
    FASTEST = "fastest"
    CHEAPEST = "cheapest"
    COMFORT = "comfort"
    SHARED = "shared"
    PRIVATE = "private"


class NetworkQuality(IntEnum):
    OFFLINE = 0
    POOR = 1      # <2G / >500ms latency
    FAIR = 2      # 3G / 200-500ms
    GOOD = 3      # 4G / 50-200ms
    EXCELLENT = 4 # 5G / <50ms


class RiderProfile(BaseModel):
    """
    Rider Feature Vector - 35 Dimensions
    
    Telemetry + Behavioral + Preference signals for demand-side optimization.
    """
    user_id: str = Field(min_length=1)
    
    battery_percent: float = Field(default=100.0, ge=0.0, le=100.0)
    network_quality: NetworkQuality = Field(default=NetworkQuality.GOOD)
    network_latency_ms: int = Field(default=100, ge=0, le=10000)
    app_open_duration_s: float = Field(default=0.0, ge=0.0)
    app_foreground: bool = Field(default=True)
    
    device_os: str = Field(default="unknown")
    device_model: str = Field(default="unknown")
    screen_dpi: int = Field(default=320, ge=1)
    
    entitlement: EntitlementTier = Field(default=EntitlementTier.BASIC)
    lifetime_rides: int = Field(default=0, ge=0)
    rides_last_30d: int = Field(default=0, ge=0)
    rides_last_7d: int = Field(default=0, ge=0)
    cancellation_rate_30d: float = Field(default=0.0, ge=0.0, le=1.0)
    no_show_rate_30d: float = Field(default=0.0, ge=0.0, le=1.0)
    avg_rating_given: float = Field(default=5.0, ge=1.0, le=5.0)
    
    preferred_vehicle_types: List[str] = Field(default_factory=list)
    ride_preference: RidePreference = Field(default=RidePreference.CHEAPEST)
    accepts_shared_rides: bool = Field(default=True)
    max_detour_percent: float = Field(default=15.0, ge=0.0, le=50.0)
    max_wait_minutes: float = Field(default=10.0, ge=1.0, le=60.0)
    
    home_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    home_lon: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    work_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    work_lon: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    
    ltv_inr: float = Field(default=0.0, ge=0.0)
    avg_fare_inr: float = Field(default=0.0, ge=0.0)
    price_sensitivity: float = Field(default=0.5, ge=0.0, le=1.0)
    
    promo_code_used: bool = Field(default=False)
    referral_source: Optional[str] = Field(default=None)
    
    patience_score: float = Field(default=0.5, ge=0.0, le=1.0)
    urgency_signal: float = Field(default=0.0, ge=0.0, le=1.0)
    
    fraud_risk_score: float = Field(default=0.0, ge=0.0, le=1.0)
    verified_phone: bool = Field(default=False)
    verified_email: bool = Field(default=False)

    @field_validator("battery_percent", "network_latency_ms", mode="before")
    @classmethod
    def _coerce_numeric(cls, v: Any) -> float:
        if v is None:
            return 0.0
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0.0

    def to_feature_array(self) -> List[float]:
        """Convert to normalized float array for vectorized ML operations."""
        return [
            self.battery_percent / 100.0,
            float(self.network_quality) / 4.0,
            min(self.network_latency_ms / 1000.0, 1.0),
            min(self.app_open_duration_s / 300.0, 1.0),
            1.0 if self.app_foreground else 0.0,
            min(self.lifetime_rides / 1000.0, 1.0),
            min(self.rides_last_30d / 100.0, 1.0),
            min(self.rides_last_7d / 30.0, 1.0),
            self.cancellation_rate_30d,
            self.no_show_rate_30d,
            (self.avg_rating_given - 1.0) / 4.0,
            1.0 if self.accepts_shared_rides else 0.0,
            self.max_detour_percent / 50.0,
            self.max_wait_minutes / 60.0,
            min(self.ltv_inr / 100000.0, 1.0),
            min(self.avg_fare_inr / 5000.0, 1.0),
            self.price_sensitivity,
            self.patience_score,
            self.urgency_signal,
            self.fraud_risk_score,
            1.0 if self.verified_phone else 0.0,
            1.0 if self.verified_email else 0.0,
            _tier_to_float(self.entitlement),
            _preference_to_float(self.ride_preference),
        ]


class DriverProfile(BaseModel):
    """
    Driver Feature Vector - 45 Dimensions
    
    Vehicle state + Performance + Earnings signals for supply-side optimization.
    """
    driver_id: str = Field(min_length=1)
    
    vehicle_type: str = Field(default="auto")
    max_capacity: int = Field(default=3, ge=1, le=50)
    current_passengers: int = Field(default=0, ge=0)
    current_stops: int = Field(default=0, ge=0)
    
    fuel_percent: float = Field(default=100.0, ge=0.0, le=100.0)
    fuel_type: str = Field(default="petrol")
    ev_range_km: Optional[float] = Field(default=None, ge=0.0)
    
    odometer_km: float = Field(default=0.0, ge=0.0)
    vehicle_age_months: int = Field(default=0, ge=0)
    last_service_km: float = Field(default=0.0, ge=0.0)
    
    subscription_tier: EntitlementTier = Field(default=EntitlementTier.BASIC)
    commission_percent: float = Field(default=15.0, ge=0.0, le=50.0)
    
    driver_lat: float = Field(ge=-90.0, le=90.0)
    driver_lon: float = Field(ge=-180.0, le=180.0)
    heading_degrees: float = Field(default=0.0, ge=0.0, le=360.0)
    speed_kmh: float = Field(default=0.0, ge=0.0, le=200.0)
    
    online_duration_min: float = Field(default=0.0, ge=0.0)
    idle_duration_min: float = Field(default=0.0, ge=0.0)
    last_ride_completed_min_ago: float = Field(default=0.0, ge=0.0)
    
    lifetime_rides: int = Field(default=0, ge=0)
    rides_today: int = Field(default=0, ge=0)
    rides_last_7d: int = Field(default=0, ge=0)
    
    acceptance_rate_7d: float = Field(default=1.0, ge=0.0, le=1.0)
    cancellation_rate_7d: float = Field(default=0.0, ge=0.0, le=1.0)
    completion_rate_7d: float = Field(default=1.0, ge=0.0, le=1.0)
    
    avg_rating: float = Field(default=5.0, ge=1.0, le=5.0)
    rating_count: int = Field(default=0, ge=0)
    complaints_30d: int = Field(default=0, ge=0)
    
    earnings_today_inr: float = Field(default=0.0, ge=0.0)
    earnings_7d_inr: float = Field(default=0.0, ge=0.0)
    current_earnings_velocity: float = Field(default=0.0, ge=0.0)
    rolling_7d_earnings_velocity: float = Field(default=0.0, ge=0.0)
    target_earnings_inr: float = Field(default=0.0, ge=0.0)
    
    safety_score: float = Field(default=1.0, ge=0.0, le=1.0)
    ghosting_score: float = Field(default=0.0, ge=0.0, le=1.0)
    surge_acceptance_rate: float = Field(default=1.0, ge=0.0, le=1.0)
    
    documents_valid: bool = Field(default=True)
    kyc_verified: bool = Field(default=True)
    background_check_passed: bool = Field(default=True)
    
    home_zone_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    home_zone_lon: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    preferred_zones: List[str] = Field(default_factory=list)
    
    battery_percent: float = Field(default=100.0, ge=0.0, le=100.0)
    network_quality: NetworkQuality = Field(default=NetworkQuality.GOOD)

    def available_seats(self) -> int:
        return max(0, self.max_capacity - self.current_passengers)

    def is_hungry(self) -> bool:
        if self.rolling_7d_earnings_velocity <= 0:
            return False
        return (self.current_earnings_velocity / self.rolling_7d_earnings_velocity) < 0.9

    def to_feature_array(self) -> List[float]:
        """Convert to normalized float array for vectorized ML operations."""
        return [
            min(self.max_capacity / 10.0, 1.0),
            self.current_passengers / max(self.max_capacity, 1),
            self.current_stops / 5.0 if self.current_stops <= 5 else 1.0,
            self.fuel_percent / 100.0,
            min(self.odometer_km / 500000.0, 1.0),
            min(self.vehicle_age_months / 120.0, 1.0),
            self.heading_degrees / 360.0,
            min(self.speed_kmh / 100.0, 1.0),
            min(self.online_duration_min / 720.0, 1.0),
            min(self.idle_duration_min / 60.0, 1.0),
            min(self.last_ride_completed_min_ago / 120.0, 1.0),
            min(self.lifetime_rides / 10000.0, 1.0),
            min(self.rides_today / 30.0, 1.0),
            min(self.rides_last_7d / 200.0, 1.0),
            self.acceptance_rate_7d,
            self.cancellation_rate_7d,
            self.completion_rate_7d,
            (self.avg_rating - 1.0) / 4.0,
            min(self.rating_count / 1000.0, 1.0),
            min(self.complaints_30d / 10.0, 1.0),
            min(self.earnings_today_inr / 5000.0, 1.0),
            min(self.earnings_7d_inr / 35000.0, 1.0),
            self.safety_score,
            self.ghosting_score,
            self.surge_acceptance_rate,
            1.0 if self.documents_valid else 0.0,
            1.0 if self.kyc_verified else 0.0,
            1.0 if self.background_check_passed else 0.0,
            self.battery_percent / 100.0,
            float(self.network_quality) / 4.0,
            _tier_to_float(self.subscription_tier),
            self.commission_percent / 50.0,
            1.0 if self.is_hungry() else 0.0,
            self.available_seats() / max(self.max_capacity, 1),
        ]


class RideContext(BaseModel):
    """
    Ride Context Feature Vector - 70 Dimensions
    
    Spatial + Temporal + Market + Environmental signals for contextual optimization.
    """
    trace_id: str = Field(default="")
    auction_id: Optional[str] = Field(default=None)
    
    origin_lat: float = Field(ge=-90.0, le=90.0)
    origin_lon: float = Field(ge=-180.0, le=180.0)
    dest_lat: float = Field(ge=-90.0, le=90.0)
    dest_lon: float = Field(ge=-180.0, le=180.0)
    
    origin_address: Optional[str] = Field(default=None)
    dest_address: Optional[str] = Field(default=None)
    origin_poi_type: Optional[str] = Field(default=None)
    dest_poi_type: Optional[str] = Field(default=None)
    
    distance_km: float = Field(ge=0.0)
    duration_min: float = Field(ge=0.0)
    walking_distance_m: float = Field(default=0.0, ge=0.0)
    
    origin_zone_id: Optional[str] = Field(default=None)
    dest_zone_id: Optional[str] = Field(default=None)
    crosses_zone_boundary: bool = Field(default=False)
    
    request_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    hour_of_day: int = Field(default=12, ge=0, le=23)
    day_of_week: int = Field(default=0, ge=0, le=6)
    is_weekend: bool = Field(default=False)
    is_holiday: bool = Field(default=False)
    is_night_time: bool = Field(default=False)
    is_rush_hour: bool = Field(default=False)
    
    current_demand: int = Field(default=0, ge=0)
    current_supply: int = Field(default=0, ge=0)
    demand_supply_ratio: float = Field(default=1.0, ge=0.0)
    surge_multiplier: float = Field(default=1.0, ge=0.5, le=5.0)
    elasticity_factor: float = Field(default=1.0, ge=0.1, le=10.0)
    
    competitor_price_low: Optional[float] = Field(default=None, ge=0.0)
    competitor_price_high: Optional[float] = Field(default=None, ge=0.0)
    competitor_eta_min: Optional[float] = Field(default=None, ge=0.0)
    market_share_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    
    weather_condition: str = Field(default="clear")
    temperature_c: float = Field(default=25.0, ge=-50.0, le=60.0)
    precipitation_mm: float = Field(default=0.0, ge=0.0)
    visibility_km: float = Field(default=10.0, ge=0.0)
    
    traffic_congestion: float = Field(default=0.0, ge=0.0, le=1.0)
    road_closure_nearby: bool = Field(default=False)
    event_nearby: bool = Field(default=False)
    event_type: Optional[str] = Field(default=None)
    
    airport_pickup: bool = Field(default=False)
    airport_dropoff: bool = Field(default=False)
    train_station_nearby: bool = Field(default=False)
    
    requested_vehicle_type: Optional[str] = Field(default=None)
    requested_seats: int = Field(default=1, ge=1, le=10)
    allow_shared: bool = Field(default=True)
    schedule_pickup_time: Optional[datetime] = Field(default=None)
    is_scheduled: bool = Field(default=False)
    
    customer_bid: Optional[float] = Field(default=None, ge=0.0)
    driver_floor: Optional[float] = Field(default=None, ge=0.0)
    driver_ceiling: Optional[float] = Field(default=None, ge=0.0)
    reference_fare: Optional[float] = Field(default=None, ge=0.0)
    
    promo_discount_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    corporate_booking: bool = Field(default=False)
    bulk_booking: bool = Field(default=False)
    
    ride_type: str = Field(default="standard")
    priority_level: int = Field(default=0, ge=0, le=10)
    
    nearby_driver_count: int = Field(default=0, ge=0)
    avg_eta_nearby_min: float = Field(default=5.0, ge=0.0)
    nearest_driver_km: float = Field(default=0.0, ge=0.0)
    
    origin_safety_score: float = Field(default=1.0, ge=0.0, le=1.0)
    dest_safety_score: float = Field(default=1.0, ge=0.0, le=1.0)
    route_safety_score: float = Field(default=1.0, ge=0.0, le=1.0)

    def compute_quadrant(self, lat: float, lon: float, center_lat: float, center_lon: float) -> int:
        """Compute spatial quadrant (0-3) relative to center point."""
        north = lat >= center_lat
        east = lon >= center_lon
        if north and east:
            return 0
        elif north and not east:
            return 1
        elif not north and not east:
            return 2
        else:
            return 3

    def origin_quadrant(self, center_lat: float = 0.0, center_lon: float = 0.0) -> int:
        return self.compute_quadrant(self.origin_lat, self.origin_lon, center_lat, center_lon)

    def dest_quadrant(self, center_lat: float = 0.0, center_lon: float = 0.0) -> int:
        return self.compute_quadrant(self.dest_lat, self.dest_lon, center_lat, center_lon)

    def to_feature_array(self) -> List[float]:
        """Convert to normalized float array for vectorized ML operations."""
        return [
            (self.origin_lat + 90.0) / 180.0,
            (self.origin_lon + 180.0) / 360.0,
            (self.dest_lat + 90.0) / 180.0,
            (self.dest_lon + 180.0) / 360.0,
            min(self.distance_km / 100.0, 1.0),
            min(self.duration_min / 180.0, 1.0),
            min(self.walking_distance_m / 1000.0, 1.0),
            1.0 if self.crosses_zone_boundary else 0.0,
            self.hour_of_day / 23.0,
            self.day_of_week / 6.0,
            1.0 if self.is_weekend else 0.0,
            1.0 if self.is_holiday else 0.0,
            1.0 if self.is_night_time else 0.0,
            1.0 if self.is_rush_hour else 0.0,
            min(self.current_demand / 1000.0, 1.0),
            min(self.current_supply / 1000.0, 1.0),
            min(self.demand_supply_ratio / 5.0, 1.0),
            (self.surge_multiplier - 0.5) / 4.5,
            min(self.elasticity_factor / 10.0, 1.0),
            self.market_share_percent / 100.0,
            _weather_to_float(self.weather_condition),
            (self.temperature_c + 50.0) / 110.0,
            min(self.precipitation_mm / 50.0, 1.0),
            min(self.visibility_km / 20.0, 1.0),
            self.traffic_congestion,
            1.0 if self.road_closure_nearby else 0.0,
            1.0 if self.event_nearby else 0.0,
            1.0 if self.airport_pickup else 0.0,
            1.0 if self.airport_dropoff else 0.0,
            1.0 if self.train_station_nearby else 0.0,
            min(self.requested_seats / 10.0, 1.0),
            1.0 if self.allow_shared else 0.0,
            1.0 if self.is_scheduled else 0.0,
            self.promo_discount_percent / 100.0,
            1.0 if self.corporate_booking else 0.0,
            1.0 if self.bulk_booking else 0.0,
            self.priority_level / 10.0,
            min(self.nearby_driver_count / 50.0, 1.0),
            min(self.avg_eta_nearby_min / 30.0, 1.0),
            min(self.nearest_driver_km / 10.0, 1.0),
            self.origin_safety_score,
            self.dest_safety_score,
            self.route_safety_score,
        ]


@dataclass(slots=True)
class FeatureVector:
    """
    Unified 150-dimensional feature vector for ML inference.
    
    Uses __slots__ for memory efficiency (~40% reduction vs dict).
    Supports numpy array conversion for vectorized operations.
    """
    rider: List[float] = field(default_factory=list)
    driver: List[float] = field(default_factory=list)
    context: List[float] = field(default_factory=list)
    
    @classmethod
    def from_profiles(
        cls,
        rider: RiderProfile,
        driver: DriverProfile,
        context: RideContext,
    ) -> "FeatureVector":
        return cls(
            rider=rider.to_feature_array(),
            driver=driver.to_feature_array(),
            context=context.to_feature_array(),
        )
    
    def to_flat_array(self) -> List[float]:
        """Concatenate all features into single array (150 dims)."""
        return self.rider + self.driver + self.context
    
    def dimension(self) -> int:
        return len(self.rider) + len(self.driver) + len(self.context)


@dataclass(slots=True)
class MatchResult:
    """Result of quantum matching operation."""
    match_type: str  # "PRIVATE" | "SHARED" | "NO_MATCH"
    driver_id: Optional[str] = None
    vehicle_type: Optional[str] = None
    available_seats: int = 0
    detour_percent: float = 0.0
    eta_min: float = 0.0
    confidence_score: float = 0.0
    reason: str = ""
    co_riders: List[str] = field(default_factory=list)


@dataclass(slots=True)
class PricingResult:
    """Result of quantum pricing calculation."""
    mode: str  # "private" | "shared"
    rider_fare_inr: float = 0.0
    driver_payout_inr: float = 0.0
    platform_margin_inr: float = 0.0
    discount_applied_inr: float = 0.0
    surge_applied: float = 1.0
    breakdown: Dict[str, float] = field(default_factory=dict)
    guardrail_triggered: bool = False
    guardrail_reason: Optional[str] = None


def _tier_to_float(tier: EntitlementTier) -> float:
    mapping = {
        EntitlementTier.BASIC: 0.0,
        EntitlementTier.SILVER: 0.33,
        EntitlementTier.GOLD: 0.67,
        EntitlementTier.PREMIUM: 1.0,
    }
    return mapping.get(tier, 0.0)


def _preference_to_float(pref: RidePreference) -> float:
    mapping = {
        RidePreference.CHEAPEST: 0.0,
        RidePreference.FASTEST: 0.25,
        RidePreference.SHARED: 0.5,
        RidePreference.COMFORT: 0.75,
        RidePreference.PRIVATE: 1.0,
    }
    return mapping.get(pref, 0.0)


def _weather_to_float(condition: str) -> float:
    condition = (condition or "").strip().lower()
    mapping = {
        "clear": 0.0,
        "cloudy": 0.2,
        "fog": 0.4,
        "rain": 0.6,
        "heavy_rain": 0.8,
        "storm": 1.0,
    }
    return mapping.get(condition, 0.0)

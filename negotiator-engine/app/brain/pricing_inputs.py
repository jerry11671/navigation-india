"""
Pricing Inputs - God Variables for Level 2100 Quantum Pricing

Real-time chaotic data that influences pricing decisions.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional


class EventType(str, Enum):
    CONCERT = "concert"
    SPORTS_MATCH = "sports_match"
    PROTEST = "protest"
    FESTIVAL = "festival"
    CONFERENCE = "conference"
    AIRPORT_RUSH = "airport_rush"
    NONE = "none"


class CongestionTrend(str, Enum):
    RISING = "rising"
    FALLING = "falling"
    STABLE = "stable"
    CRITICAL = "critical"


class RoadCondition(str, Enum):
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    HAZARDOUS = "hazardous"


@dataclass
class WeatherContext:
    """Real-time weather conditions affecting operations."""
    rain_intensity: float = 0.0  # 0-10 scale (0=clear, 10=torrential)
    flood_risk: bool = False
    temperature_celsius: float = 25.0
    visibility_km: float = 10.0  # Visibility in km
    wind_speed_kmh: float = 0.0
    is_extreme: bool = False  # Cyclone, storm, etc.
    
    def get_weather_multiplier(self) -> float:
        """Calculate weather impact multiplier (1.0 = normal)."""
        multiplier = 1.0
        
        # Rain impact
        if self.rain_intensity > 7:
            multiplier += 0.30  # Heavy rain: +30%
        elif self.rain_intensity > 4:
            multiplier += 0.15  # Moderate rain: +15%
        elif self.rain_intensity > 0:
            multiplier += 0.05  # Light rain: +5%
        
        # Flood risk
        if self.flood_risk:
            multiplier += 0.50  # Flood risk: +50%
        
        # Extreme weather
        if self.is_extreme:
            multiplier += 1.00  # Extreme: +100%
        
        # Poor visibility
        if self.visibility_km < 1.0:
            multiplier += 0.25  # Very poor visibility: +25%
        elif self.visibility_km < 3.0:
            multiplier += 0.10  # Poor visibility: +10%
        
        return min(multiplier, 3.0)  # Cap at 3x


@dataclass
class EventContext:
    """Real-time events affecting demand."""
    event_type: EventType = EventType.NONE
    demand_multiplier: float = 1.0  # Expected demand surge
    event_capacity: int = 0  # Number of attendees
    end_time_minutes: Optional[int] = None  # Minutes until event ends
    distance_km: float = 0.0  # Distance from event
    is_ending_soon: bool = False  # Event ending in <30 min
    
    def get_event_multiplier(self, distance_from_event_km: float) -> float:
        """Calculate event impact based on proximity and timing."""
        if self.event_type == EventType.NONE:
            return 1.0
        
        # Distance decay (events only affect nearby areas)
        if distance_from_event_km > 5.0:
            return 1.0  # Too far, no impact
        
        distance_factor = max(0.0, 1.0 - (distance_from_event_km / 5.0))
        
        # Ending surge (mass exodus)
        if self.is_ending_soon:
            return 1.0 + (self.demand_multiplier - 1.0) * distance_factor * 1.5
        
        return 1.0 + (self.demand_multiplier - 1.0) * distance_factor


@dataclass
class TrafficContext:
    """Real-time traffic and road conditions."""
    friction_score: float = 0.0  # 0-100 (0=free flow, 100=gridlock)
    road_condition: RoadCondition = RoadCondition.GOOD
    congestion_trend: CongestionTrend = CongestionTrend.STABLE
    average_speed_kmh: float = 40.0
    incident_count: int = 0  # Accidents, roadblocks
    construction_zones: int = 0
    
    def get_traffic_multiplier(self) -> float:
        """Calculate traffic impact multiplier."""
        multiplier = 1.0
        
        # Friction/congestion impact
        if self.friction_score > 80:
            multiplier += 0.40  # Severe congestion: +40%
        elif self.friction_score > 60:
            multiplier += 0.25  # Heavy congestion: +25%
        elif self.friction_score > 40:
            multiplier += 0.15  # Moderate congestion: +15%
        elif self.friction_score > 20:
            multiplier += 0.05  # Light congestion: +5%
        
        # Road condition impact
        if self.road_condition == RoadCondition.HAZARDOUS:
            multiplier += 0.50
        elif self.road_condition == RoadCondition.POOR:
            multiplier += 0.20
        elif self.road_condition == RoadCondition.FAIR:
            multiplier += 0.10
        
        # Incidents
        multiplier += min(self.incident_count * 0.10, 0.50)  # +10% per incident, max +50%
        
        # Trend adjustment (predictive)
        if self.congestion_trend == CongestionTrend.RISING:
            multiplier += 0.10  # Getting worse: +10%
        elif self.congestion_trend == CongestionTrend.CRITICAL:
            multiplier += 0.30  # Critical: +30%
        
        return min(multiplier, 2.5)  # Cap at 2.5x


@dataclass
class DriverContext:
    """Driver-specific context for burnout and stress."""
    burnout_score: float = 0.0  # 0-100 (100=completely burned out)
    shift_duration_hours: float = 0.0
    stress_index: float = 0.0  # 0-10
    consecutive_rides: int = 0
    last_break_minutes_ago: int = 0
    earnings_velocity: float = 0.0  # INR/hour
    
    def needs_incentive(self) -> bool:
        """Check if driver needs incentive to accept."""
        return (
            self.burnout_score > 70 or
            self.shift_duration_hours > 10 or
            self.stress_index > 7 or
            self.last_break_minutes_ago > 180
        )
    
    def get_incentive_multiplier(self) -> float:
        """Calculate incentive needed to motivate driver."""
        if not self.needs_incentive():
            return 1.0
        
        multiplier = 1.0
        
        if self.burnout_score > 80:
            multiplier += 0.25  # High burnout: +25% to driver
        elif self.burnout_score > 70:
            multiplier += 0.15
        
        if self.shift_duration_hours > 12:
            multiplier += 0.20  # Long shift: +20%
        elif self.shift_duration_hours > 10:
            multiplier += 0.10
        
        return min(multiplier, 1.5)  # Cap at 1.5x


@dataclass
class CompetitorContext:
    """Competitor pricing intelligence."""
    competitor_surge: float = 1.0  # Their surge multiplier
    price_delta_percent: float = 0.0  # Our price vs theirs (-0.15 = we're 15% cheaper)
    availability_ratio: float = 1.0  # Their supply/demand ratio
    eta_delta_minutes: float = 0.0  # Our ETA vs theirs
    
    def get_competitive_multiplier(self) -> float:
        """Calculate competitive positioning multiplier."""
        # If competitor is surging heavily, we can surge slightly less and capture volume
        if self.competitor_surge > 2.0:
            # Undercut by 15%
            return self.competitor_surge * 0.85
        elif self.competitor_surge > 1.5:
            # Undercut by 10%
            return self.competitor_surge * 0.90
        elif self.competitor_surge > 1.2:
            # Match them
            return self.competitor_surge
        
        # If they're not surging, maintain competitive pricing
        return 1.0


@dataclass
class SupplyDemandContext:
    """Real-time supply-demand dynamics."""
    active_requests: int = 0
    available_drivers: int = 0
    acceptance_rate: float = 0.0  # Current acceptance rate
    average_wait_time_min: float = 0.0
    cancellation_rate: float = 0.0
    
    @property
    def demand_supply_ratio(self) -> float:
        """Calculate demand/supply ratio."""
        if self.available_drivers == 0:
            return 10.0  # Extreme shortage
        return self.active_requests / self.available_drivers
    
    def get_surge_multiplier(self) -> float:
        """Calculate surge based on supply-demand."""
        ratio = self.demand_supply_ratio
        
        if ratio > 5.0:
            return 3.0  # Extreme shortage: 3x
        elif ratio > 3.0:
            return 2.5  # Severe shortage: 2.5x
        elif ratio > 2.0:
            return 2.0  # High demand: 2x
        elif ratio > 1.5:
            return 1.5  # Moderate demand: 1.5x
        elif ratio > 1.0:
            return 1.2  # Slight demand: 1.2x
        elif ratio < 0.5:
            return 0.85  # Oversupply: 0.85x (discount)
        else:
            return 1.0  # Balanced


@dataclass
class BackhaulContext:
    """Backhaul opportunity for cargo (empty return trip)."""
    has_return_cargo: bool = False
    return_probability: float = 0.0  # 0-1 probability of finding return cargo
    return_distance_km: float = 0.0
    empty_km_saved: float = 0.0
    
    def get_backhaul_discount(self) -> float:
        """Calculate discount if backhaul opportunity exists."""
        if self.has_return_cargo:
            # Confirmed return cargo: 30% discount
            return 0.70
        
        if self.return_probability > 0.7:
            # High probability: 20% discount
            return 0.80
        elif self.return_probability > 0.4:
            # Medium probability: 10% discount
            return 0.90
        
        return 1.0  # No discount


@dataclass
class MarketContext:
    """Complete market context for quantum pricing."""
    geohash: str
    timestamp: float
    
    # Core contexts
    weather: WeatherContext
    event: EventContext
    traffic: TrafficContext
    supply_demand: SupplyDemandContext
    competitor: CompetitorContext
    
    # Optional contexts
    driver: Optional[DriverContext] = None
    backhaul: Optional[BackhaulContext] = None
    
    # Geographic metadata
    zone_type: str = "urban"  # urban, suburban, rural
    is_airport_zone: bool = False
    is_commercial_zone: bool = False
    is_residential_zone: bool = False


@dataclass
class FairnessGuardrails:
    """Guardrails to ensure customers never feel looted."""
    max_total_multiplier: float = 3.0  # Never exceed 3x base price
    max_weather_surge: float = 2.0  # Weather alone can't cause >2x
    max_event_surge: float = 2.5  # Event alone can't cause >2.5x
    max_traffic_surge: float = 2.0  # Traffic alone can't cause >2x
    
    # Transparency thresholds
    explain_threshold: float = 1.3  # Explain pricing if >1.3x base
    warning_threshold: float = 2.0  # Warn customer if >2x base
    
    # Customer protection
    loyalty_discount_percent: float = 10.0  # Loyal customers get 10% off surge
    first_time_user_cap: float = 1.5  # First-time users capped at 1.5x
    subscription_surge_cap: float = 1.5  # Subscribers capped at 1.5x
    
    def apply_guardrails(
        self,
        base_price: float,
        calculated_price: float,
        is_loyal: bool = False,
        is_first_time: bool = False,
        is_subscriber: bool = False,
    ) -> tuple[float, List[str]]:
        """
        Apply fairness guardrails and return adjusted price + explanations.
        
        Returns:
            (adjusted_price, explanation_list)
        """
        multiplier = calculated_price / base_price if base_price > 0 else 1.0
        explanations = []
        
        # Apply caps
        if is_first_time and multiplier > self.first_time_user_cap:
            calculated_price = base_price * self.first_time_user_cap
            explanations.append(f"First-time user protection: capped at {self.first_time_user_cap}x")
        
        if is_subscriber and multiplier > self.subscription_surge_cap:
            calculated_price = base_price * self.subscription_surge_cap
            explanations.append(f"Subscriber protection: capped at {self.subscription_surge_cap}x")
        
        if multiplier > self.max_total_multiplier:
            calculated_price = base_price * self.max_total_multiplier
            explanations.append(f"Maximum surge protection: capped at {self.max_total_multiplier}x")
        
        # Apply loyalty discount
        if is_loyal and multiplier > 1.0:
            discount = (calculated_price - base_price) * (self.loyalty_discount_percent / 100)
            calculated_price -= discount
            explanations.append(f"Loyalty discount: -{self.loyalty_discount_percent}% on surge")
        
        # Generate transparency messages
        final_multiplier = calculated_price / base_price if base_price > 0 else 1.0
        
        if final_multiplier > self.warning_threshold:
            explanations.append(f"⚠️ High demand pricing ({final_multiplier:.1f}x)")
        elif final_multiplier > self.explain_threshold:
            explanations.append(f"ℹ️ Dynamic pricing active ({final_multiplier:.1f}x)")
        
        return calculated_price, explanations


# Global fairness guardrails
FAIRNESS_GUARDRAILS = FairnessGuardrails()

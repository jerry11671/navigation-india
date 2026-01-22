"""
Data Simulator - Generate Realistic Test Data When Real-Time Data Absent

Simulates weather, events, traffic, and market data for testing.
Automatically purged in production.
"""

from __future__ import annotations

import os
import random
import time
from datetime import datetime
from typing import Dict, List, Optional

from app.brain.pricing_inputs import (
    MarketContext,
    WeatherContext,
    EventContext,
    TrafficContext,
    SupplyDemandContext,
    CompetitorContext,
    EventType,
    CongestionTrend,
    RoadCondition,
)


class DataSimulator:
    """
    Simulates realistic data when real-time sources unavailable.
    
    IMPORTANT: Only active when ENV != 'prod'
    Automatically disabled in production.
    
    Simulates:
    - Weather patterns (monsoon, heat waves, clear days)
    - Events (concerts, sports, festivals)
    - Traffic (peak hours, incidents, congestion)
    - Supply/demand dynamics
    - Competitor pricing
    """
    
    def __init__(self):
        self.env = os.getenv("ENV", "dev")
        self.simulation_enabled = self.env != "prod"
        
        if not self.simulation_enabled:
            print("⚠️ Data Simulator DISABLED in production")
    
    def is_enabled(self) -> bool:
        """Check if simulation is enabled (dev/staging only)."""
        return self.simulation_enabled
    
    def simulate_market_context(self, geohash: str) -> MarketContext:
        """
        Simulate complete market context.
        
        Only works in dev/staging. Returns None in production.
        
        Args:
            geohash: Geographic hash
            
        Returns:
            Simulated MarketContext or None if production
        """
        if not self.simulation_enabled:
            raise RuntimeError("Data simulation disabled in production")
        
        hour = datetime.now().hour
        weekday = datetime.now().weekday()
        
        # Simulate weather
        weather = self._simulate_weather(hour)
        
        # Simulate events
        event = self._simulate_events(hour, weekday)
        
        # Simulate traffic
        traffic = self._simulate_traffic(hour, weekday)
        
        # Simulate supply/demand
        supply_demand = self._simulate_supply_demand(hour, weekday)
        
        # Simulate competitor
        competitor = self._simulate_competitor(hour)
        
        return MarketContext(
            geohash=geohash,
            timestamp=time.time(),
            weather=weather,
            event=event,
            traffic=traffic,
            supply_demand=supply_demand,
            competitor=competitor,
            zone_type="urban",
            is_airport_zone=False,
            is_commercial_zone=True,
            is_residential_zone=False,
        )
    
    def _simulate_weather(self, hour: int) -> WeatherContext:
        """Simulate realistic weather patterns."""
        # Monsoon season simulation (June-September)
        month = datetime.now().month
        is_monsoon = 6 <= month <= 9
        
        # Morning/evening rain probability higher
        is_rain_time = (6 <= hour <= 9) or (16 <= hour <= 19)
        
        if is_monsoon and is_rain_time:
            rain_prob = 0.4
        elif is_monsoon:
            rain_prob = 0.2
        else:
            rain_prob = 0.05
        
        is_raining = random.random() < rain_prob
        rain_intensity = random.uniform(5, 9) if is_raining else 0.0
        
        # Flood risk in heavy monsoon rain
        flood_risk = is_raining and rain_intensity > 7 and random.random() > 0.8
        
        # Temperature patterns
        if 6 <= hour <= 10:
            temp = random.uniform(22, 28)
        elif 11 <= hour <= 16:
            temp = random.uniform(28, 35)
        else:
            temp = random.uniform(20, 26)
        
        return WeatherContext(
            rain_intensity=rain_intensity,
            flood_risk=flood_risk,
            temperature_celsius=temp,
            visibility_km=random.uniform(2, 5) if is_raining else 10.0,
            wind_speed_kmh=random.uniform(15, 40) if is_raining else random.uniform(5, 15),
            is_extreme=random.random() > 0.99,
        )
    
    def _simulate_events(self, hour: int, weekday: int) -> EventContext:
        """Simulate event patterns."""
        # Events typically end 9-11 PM on weekends
        is_weekend = weekday >= 5
        is_event_time = 21 <= hour <= 23
        
        if is_weekend and is_event_time:
            event_prob = 0.3
        elif is_event_time:
            event_prob = 0.15
        else:
            event_prob = 0.05
        
        has_event = random.random() < event_prob
        
        if has_event:
            event_types = [EventType.CONCERT, EventType.SPORTS_MATCH, EventType.FESTIVAL]
            event_type = random.choice(event_types)
            
            return EventContext(
                event_type=event_type,
                demand_multiplier=random.uniform(1.5, 3.5),
                event_capacity=random.randint(5000, 50000),
                end_time_minutes=random.randint(10, 90) if is_event_time else None,
                distance_km=random.uniform(0.5, 4.0),
                is_ending_soon=is_event_time and random.random() > 0.5,
            )
        
        return EventContext()
    
    def _simulate_traffic(self, hour: int, weekday: int) -> TrafficContext:
        """Simulate traffic patterns."""
        # Peak hours: 8-10 AM, 6-9 PM on weekdays
        is_weekday = weekday < 5
        is_morning_peak = is_weekday and (8 <= hour <= 10)
        is_evening_peak = is_weekday and (18 <= hour <= 21)
        
        if is_morning_peak or is_evening_peak:
            friction_score = random.uniform(60, 90)
            trend = CongestionTrend.RISING if hour in [8, 18] else CongestionTrend.STABLE
        elif 11 <= hour <= 16:
            friction_score = random.uniform(30, 50)
            trend = CongestionTrend.STABLE
        else:
            friction_score = random.uniform(10, 30)
            trend = CongestionTrend.FALLING
        
        # Random incidents
        incident_count = random.randint(0, 3) if random.random() > 0.7 else 0
        
        # Road condition
        road_conditions = [RoadCondition.EXCELLENT, RoadCondition.GOOD, RoadCondition.FAIR]
        weights = [0.2, 0.6, 0.2]
        road_condition = random.choices(road_conditions, weights=weights)[0]
        
        return TrafficContext(
            friction_score=friction_score,
            road_condition=road_condition,
            congestion_trend=trend,
            average_speed_kmh=max(10, 60 - friction_score * 0.5),
            incident_count=incident_count,
            construction_zones=random.randint(0, 2),
        )
    
    def _simulate_supply_demand(self, hour: int, weekday: int) -> SupplyDemandContext:
        """Simulate supply/demand dynamics."""
        is_weekday = weekday < 5
        is_peak = (8 <= hour <= 10) or (18 <= hour <= 21)
        
        if is_peak and is_weekday:
            active_requests = random.randint(80, 200)
            available_drivers = random.randint(40, 100)
        elif is_peak:
            active_requests = random.randint(60, 150)
            available_drivers = random.randint(50, 120)
        else:
            active_requests = random.randint(20, 60)
            available_drivers = random.randint(60, 150)
        
        return SupplyDemandContext(
            active_requests=active_requests,
            available_drivers=available_drivers,
            acceptance_rate=random.uniform(0.75, 0.95),
            average_wait_time_min=random.uniform(2, 12),
            cancellation_rate=random.uniform(0.05, 0.15),
        )
    
    def _simulate_competitor(self, hour: int) -> CompetitorContext:
        """Simulate competitor pricing."""
        is_peak = (8 <= hour <= 10) or (18 <= hour <= 21)
        
        if is_peak:
            competitor_surge = random.uniform(1.5, 2.8)
        else:
            competitor_surge = random.uniform(1.0, 1.4)
        
        # Our price delta (negative = we're cheaper)
        price_delta = random.uniform(-0.12, 0.08)
        
        return CompetitorContext(
            competitor_surge=competitor_surge,
            price_delta_percent=price_delta,
            availability_ratio=random.uniform(0.6, 1.4),
            eta_delta_minutes=random.uniform(-4, 4),
        )


# Global simulator instance
_data_simulator = DataSimulator()


def get_simulated_market_context(geohash: str) -> Optional[MarketContext]:
    """
    Get simulated market context.
    
    Returns None in production (simulation disabled).
    
    Args:
        geohash: Geographic hash
        
    Returns:
        Simulated MarketContext or None
    """
    if not _data_simulator.is_enabled():
        return None
    
    return _data_simulator.simulate_market_context(geohash)


def is_simulation_enabled() -> bool:
    """Check if data simulation is enabled."""
    return _data_simulator.is_enabled()

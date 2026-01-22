"""
Universal Ingestion Engine - The "Sense Organs" of Level 2100 Pricing

Fetches real-time chaotic data from the world and caches it for pricing engines.
"""

from __future__ import annotations

import asyncio
import json
import random
import time
from typing import Dict, List, Optional

import httpx
from loguru import logger

from app.brain.pricing_inputs import (
    MarketContext,
    WeatherContext,
    EventContext,
    TrafficContext,
    DriverContext,
    CompetitorContext,
    SupplyDemandContext,
    BackhaulContext,
    EventType,
    CongestionTrend,
    RoadCondition,
)
from app.brain.data_simulator import get_simulated_market_context, is_simulation_enabled


class IngestionService:
    """
    Universal Ingestion Engine that fetches God Variables from external sources.
    
    Data Sources:
    - Weather: OpenWeatherMap API
    - Events: Ticketmaster, local event calendars
    - Traffic: TomTom, Google Maps Traffic API
    - Competitors: Ghost account network
    - Supply/Demand: Internal Redis metrics
    """
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self.running = False
        self.cache_ttl = 60  # 1 minute cache
        
        # API keys (from environment in production)
        self.weather_api_key = "MOCK_WEATHER_KEY"
        self.traffic_api_key = "MOCK_TRAFFIC_KEY"
        self.events_api_key = "MOCK_EVENTS_KEY"
    
    async def start_ingestion_loop(self, geohashes: List[str]):
        """
        Background task to continuously fetch God Variables.
        
        Runs every 30 seconds to keep data fresh.
        """
        self.running = True
        logger.info(f"Starting ingestion loop for {len(geohashes)} geohashes")
        
        while self.running:
            try:
                # Fetch data for all monitored zones in parallel
                tasks = [self._fetch_and_cache_context(geo) for geo in geohashes]
                await asyncio.gather(*tasks, return_exceptions=True)
                
                logger.info(f"Ingestion cycle complete for {len(geohashes)} zones")
                
            except Exception as e:
                logger.error(f"Ingestion loop error: {e}")
            
            await asyncio.sleep(30)  # 30-second refresh cycle
    
    def stop_ingestion_loop(self):
        """Stop the background ingestion loop."""
        self.running = False
        logger.info("Stopping ingestion loop")
    
    async def get_market_context(
        self,
        geohash: str,
        driver_id: Optional[str] = None,
        origin_lat: Optional[float] = None,
        origin_lng: Optional[float] = None,
    ) -> MarketContext:
        """
        Public API for pricing engines to get current market context.
        
        Uses simulated data in dev/staging, real data in production.
        
        Args:
            geohash: Geographic hash for the zone
            driver_id: Optional driver ID for driver-specific context
            origin_lat: Origin latitude for event proximity
            origin_lng: Origin longitude for event proximity
            
        Returns:
            Complete MarketContext with all God Variables
        """
        # Use simulated data in dev/staging
        if is_simulation_enabled():
            logger.info(f"Using SIMULATED data for {geohash} (ENV={os.getenv('ENV', 'dev')})")
            context = get_simulated_market_context(geohash)
            if context:
                if driver_id:
                    context.driver = await self._fetch_driver_context(driver_id)
                return context
        
        # Production: Use real data only
        # Try cache first
        if self.redis:
            cached = await self._get_cached_context(geohash)
            if cached:
                # Add driver-specific context if requested
                if driver_id:
                    cached.driver = await self._fetch_driver_context(driver_id)
                return cached
        
        # Fetch fresh if cache miss
        context = await self._fetch_all_contexts(geohash)
        
        # Add driver-specific context
        if driver_id:
            context.driver = await self._fetch_driver_context(driver_id)
        
        return context
    
    async def _fetch_and_cache_context(self, geohash: str):
        """Fetch and cache market context for a geohash."""
        try:
            context = await self._fetch_all_contexts(geohash)
            await self._cache_context(geohash, context)
        except Exception as e:
            logger.error(f"Failed to fetch context for {geohash}: {e}")
    
    async def _fetch_all_contexts(self, geohash: str) -> MarketContext:
        """
        Fetch all context data in parallel.
        
        In production, these would be real API calls.
        For now, using intelligent mocks based on time/location patterns.
        """
        # Parallel fetch
        weather, event, traffic, supply_demand, competitor = await asyncio.gather(
            self._fetch_weather(geohash),
            self._fetch_events(geohash),
            self._fetch_traffic(geohash),
            self._fetch_supply_demand(geohash),
            self._fetch_competitor(geohash),
            return_exceptions=True,
        )
        
        # Handle exceptions
        if isinstance(weather, Exception):
            logger.error(f"Weather fetch failed: {weather}")
            weather = WeatherContext()
        if isinstance(event, Exception):
            logger.error(f"Event fetch failed: {event}")
            event = EventContext()
        if isinstance(traffic, Exception):
            logger.error(f"Traffic fetch failed: {traffic}")
            traffic = TrafficContext()
        if isinstance(supply_demand, Exception):
            logger.error(f"Supply/demand fetch failed: {supply_demand}")
            supply_demand = SupplyDemandContext()
        if isinstance(competitor, Exception):
            logger.error(f"Competitor fetch failed: {competitor}")
            competitor = CompetitorContext()
        
        # Determine zone type from geohash (simplified)
        zone_type = self._determine_zone_type(geohash)
        
        return MarketContext(
            geohash=geohash,
            timestamp=time.time(),
            weather=weather,
            event=event,
            traffic=traffic,
            supply_demand=supply_demand,
            competitor=competitor,
            zone_type=zone_type,
            is_airport_zone="airport" in zone_type.lower(),
            is_commercial_zone="commercial" in zone_type.lower(),
            is_residential_zone="residential" in zone_type.lower(),
        )
    
    async def _fetch_weather(self, geohash: str) -> WeatherContext:
        """
        Fetch weather data from OpenWeatherMap.
        
        In production:
        - Call OpenWeatherMap API with geohash coordinates
        - Parse response for rain, temperature, visibility, wind
        - Check for flood warnings from disaster management APIs
        """
        # Mock: Simulate realistic weather patterns
        hour = time.localtime().tm_hour
        
        # Monsoon simulation (higher rain probability 6-9 AM, 4-7 PM)
        is_monsoon_time = (6 <= hour <= 9) or (16 <= hour <= 19)
        rain_probability = 0.3 if is_monsoon_time else 0.1
        
        is_raining = random.random() < rain_probability
        rain_intensity = random.uniform(5, 9) if is_raining else 0.0
        
        # Flood risk in heavy rain
        flood_risk = is_raining and rain_intensity > 7 and random.random() > 0.7
        
        # Extreme weather (rare)
        is_extreme = random.random() > 0.98
        
        return WeatherContext(
            rain_intensity=rain_intensity,
            flood_risk=flood_risk,
            temperature_celsius=random.uniform(24, 35),
            visibility_km=random.uniform(2, 10) if is_raining else 10.0,
            wind_speed_kmh=random.uniform(10, 40) if is_extreme else random.uniform(5, 20),
            is_extreme=is_extreme,
        )
    
    async def _fetch_events(self, geohash: str) -> EventContext:
        """
        Fetch event data from Ticketmaster and local calendars.
        
        In production:
        - Query Ticketmaster API for events within 5km
        - Check local event calendars
        - Parse event capacity, timing, type
        """
        # Mock: Simulate event patterns
        hour = time.localtime().tm_hour
        
        # Events typically end 9-11 PM
        is_event_ending = 21 <= hour <= 23
        
        # Random event spike
        has_event = random.random() > 0.85 if is_event_ending else random.random() > 0.95
        
        if has_event:
            event_types = [EventType.CONCERT, EventType.SPORTS_MATCH, EventType.FESTIVAL]
            event_type = random.choice(event_types)
            
            return EventContext(
                event_type=event_type,
                demand_multiplier=random.uniform(2.0, 4.0),
                event_capacity=random.randint(5000, 50000),
                end_time_minutes=random.randint(10, 60) if is_event_ending else None,
                distance_km=random.uniform(0.5, 3.0),
                is_ending_soon=is_event_ending and random.random() > 0.5,
            )
        
        return EventContext()
    
    async def _fetch_traffic(self, geohash: str) -> TrafficContext:
        """
        Fetch traffic data from TomTom or Google Maps.
        
        In production:
        - Call TomTom Traffic API
        - Get real-time congestion scores
        - Check for incidents (accidents, construction)
        """
        # Mock: Simulate traffic patterns
        hour = time.localtime().tm_hour
        
        # Peak hours: 8-10 AM, 6-9 PM
        is_peak = (8 <= hour <= 10) or (18 <= hour <= 21)
        
        if is_peak:
            friction_score = random.uniform(50, 85)
            trend = CongestionTrend.RISING if hour in [8, 18] else CongestionTrend.STABLE
        else:
            friction_score = random.uniform(10, 40)
            trend = CongestionTrend.FALLING if hour in [11, 22] else CongestionTrend.STABLE
        
        # Random incidents
        incident_count = random.randint(0, 3) if random.random() > 0.7 else 0
        
        # Road condition
        road_conditions = [RoadCondition.EXCELLENT, RoadCondition.GOOD, RoadCondition.FAIR]
        road_condition = random.choice(road_conditions)
        
        return TrafficContext(
            friction_score=friction_score,
            road_condition=road_condition,
            congestion_trend=trend,
            average_speed_kmh=max(10, 60 - friction_score * 0.5),
            incident_count=incident_count,
            construction_zones=random.randint(0, 2),
        )
    
    async def _fetch_supply_demand(self, geohash: str) -> SupplyDemandContext:
        """
        Fetch supply/demand metrics from internal Redis.
        
        In production:
        - Query Redis for active ride requests in zone
        - Count available drivers in zone
        - Calculate acceptance rate, wait times
        """
        # Mock: Simulate supply/demand dynamics
        hour = time.localtime().tm_hour
        
        # Peak demand hours
        is_peak = (8 <= hour <= 10) or (18 <= hour <= 21)
        
        if is_peak:
            active_requests = random.randint(50, 150)
            available_drivers = random.randint(30, 80)
        else:
            active_requests = random.randint(10, 40)
            available_drivers = random.randint(40, 100)
        
        return SupplyDemandContext(
            active_requests=active_requests,
            available_drivers=available_drivers,
            acceptance_rate=random.uniform(0.7, 0.95),
            average_wait_time_min=random.uniform(2, 15),
            cancellation_rate=random.uniform(0.05, 0.20),
        )
    
    async def _fetch_competitor(self, geohash: str) -> CompetitorContext:
        """
        Fetch competitor pricing from ghost account network.
        
        In production:
        - Query ghost accounts for competitor prices
        - Compare surge multipliers
        - Track availability and ETAs
        """
        # Mock: Simulate competitor behavior
        hour = time.localtime().tm_hour
        is_peak = (8 <= hour <= 10) or (18 <= hour <= 21)
        
        if is_peak:
            competitor_surge = random.uniform(1.5, 2.5)
        else:
            competitor_surge = random.uniform(1.0, 1.3)
        
        # Our price delta (negative = we're cheaper)
        price_delta = random.uniform(-0.15, 0.10)
        
        return CompetitorContext(
            competitor_surge=competitor_surge,
            price_delta_percent=price_delta,
            availability_ratio=random.uniform(0.5, 1.5),
            eta_delta_minutes=random.uniform(-3, 3),
        )
    
    async def _fetch_driver_context(self, driver_id: str) -> DriverContext:
        """
        Fetch driver-specific context from internal systems.
        
        In production:
        - Query driver's shift duration
        - Calculate burnout score from ride history
        - Get stress indicators from behavior patterns
        """
        # Mock: Simulate driver state
        shift_duration = random.uniform(2, 14)
        
        # Burnout increases with shift duration
        burnout_base = min(shift_duration * 5, 70)
        burnout_score = burnout_base + random.uniform(0, 20)
        
        return DriverContext(
            burnout_score=burnout_score,
            shift_duration_hours=shift_duration,
            stress_index=min(burnout_score / 10, 10),
            consecutive_rides=random.randint(0, 15),
            last_break_minutes_ago=random.randint(0, 240),
            earnings_velocity=random.uniform(150, 400),
        )
    
    def _determine_zone_type(self, geohash: str) -> str:
        """Determine zone type from geohash (simplified)."""
        # In production, use geohash to lookup zone type from database
        zone_types = ["urban", "suburban", "commercial", "residential", "airport"]
        return random.choice(zone_types)
    
    async def _cache_context(self, geohash: str, context: MarketContext):
        """Cache market context in Redis."""
        if not self.redis:
            return
        
        try:
            key = f"pricing:context:{geohash}"
            value = json.dumps({
                "geohash": context.geohash,
                "timestamp": context.timestamp,
                "weather": context.weather.__dict__,
                "event": {k: v.value if hasattr(v, 'value') else v for k, v in context.event.__dict__.items()},
                "traffic": {k: v.value if hasattr(v, 'value') else v for k, v in context.traffic.__dict__.items()},
                "supply_demand": context.supply_demand.__dict__,
                "competitor": context.competitor.__dict__,
                "zone_type": context.zone_type,
                "is_airport_zone": context.is_airport_zone,
                "is_commercial_zone": context.is_commercial_zone,
                "is_residential_zone": context.is_residential_zone,
            })
            
            await self.redis.setex(key, self.cache_ttl, value)
            
        except Exception as e:
            logger.error(f"Failed to cache context: {e}")
    
    async def _get_cached_context(self, geohash: str) -> Optional[MarketContext]:
        """Get cached market context from Redis."""
        if not self.redis:
            return None
        
        try:
            key = f"pricing:context:{geohash}"
            value = await self.redis.get(key)
            
            if not value:
                return None
            
            data = json.loads(value)
            
            # Reconstruct context objects
            return MarketContext(
                geohash=data["geohash"],
                timestamp=data["timestamp"],
                weather=WeatherContext(**data["weather"]),
                event=EventContext(**data["event"]),
                traffic=TrafficContext(**data["traffic"]),
                supply_demand=SupplyDemandContext(**data["supply_demand"]),
                competitor=CompetitorContext(**data["competitor"]),
                zone_type=data["zone_type"],
                is_airport_zone=data["is_airport_zone"],
                is_commercial_zone=data["is_commercial_zone"],
                is_residential_zone=data["is_residential_zone"],
            )
            
        except Exception as e:
            logger.error(f"Failed to get cached context: {e}")
            return None


# Global ingestion engine instance
ingestion_engine = IngestionService()

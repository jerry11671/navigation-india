"""
Navigate Platform - Electric Vehicle Integration System
2100-level autonomous EV management with charging optimization

Features:
- Real-time battery monitoring
- Intelligent charging station routing
- Range anxiety prevention
- Dynamic pricing for EV rides
- Charging cost optimization
- Battery health tracking
- Green energy preference
- Carbon savings calculation
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import redis.asyncio as aioredis
import json

logger = logging.getLogger(__name__)


class EVBatteryStatus(str, Enum):
    """Battery status levels"""
    CRITICAL = "CRITICAL"  # <15%
    LOW = "LOW"  # 15-30%
    MEDIUM = "MEDIUM"  # 30-60%
    GOOD = "GOOD"  # 60-80%
    FULL = "FULL"  # >80%


class ChargingSpeed(str, Enum):
    """Charging station types"""
    SLOW = "SLOW"  # 3-7 kW (home)
    FAST = "FAST"  # 22-50 kW (public)
    RAPID = "RAPID"  # 50-150 kW (highway)
    ULTRA_RAPID = "ULTRA_RAPID"  # 150-350 kW (Tesla Supercharger)


@dataclass
class EVVehicle:
    """Electric vehicle details"""
    vehicle_id: int
    driver_id: int
    make: str
    model: str
    year: int
    battery_capacity_kwh: float
    current_battery_percent: float
    current_battery_kwh: float
    range_km: float
    charging_port_type: str  # CCS, CHAdeMO, Type 2
    max_charging_power_kw: float
    location_lat: float
    location_lng: float
    last_updated: datetime


@dataclass
class ChargingStation:
    """Charging station info"""
    station_id: str
    name: str
    latitude: float
    longitude: float
    available_ports: int
    total_ports: int
    charging_speed: ChargingSpeed
    power_kw: float
    cost_per_kwh: float
    distance_km: float
    estimated_charging_time_minutes: int
    is_green_energy: bool  # Solar/wind powered
    operator: str
    real_time_availability: bool


@dataclass
class RangeOptimization:
    """Range optimization result"""
    current_range_km: float
    required_range_km: float
    is_sufficient: bool
    nearest_charging_station: Optional[ChargingStation]
    recommended_charge_percent: int
    estimated_cost: float
    estimated_time_minutes: int
    route_optimization: Dict
    carbon_savings_vs_ice: float  # kg CO2


class ElectricVehicleIntegration:
    """
    2100-level autonomous EV management system
    
    Capabilities:
    - Real-time battery monitoring with predictive alerts
    - Intelligent charging station recommendations
    - Route optimization considering charging needs
    - Dynamic pricing for EV vs ICE rides
    - Battery health tracking and degradation prediction
    - Green energy preference with cost optimization
    """
    
    def __init__(self, redis_url: str, db_session: AsyncSession):
        self.redis_url = redis_url
        self.db = db_session
        self.redis: Optional[aioredis.Redis] = None
        
        # Configuration
        self.low_battery_threshold = 30  # Alert at 30%
        self.critical_battery_threshold = 15  # Critical at 15%
        self.optimal_charge_target = 80  # Charge to 80% for battery health
        
        # Cost factors
        self.ev_discount_percent = 10  # 10% discount for EV rides
        self.green_energy_bonus = 5  # Additional 5% discount for green charging
        
        # Range calculation factors
        self.city_efficiency_kwh_per_km = 0.18  # Urban driving
        self.highway_efficiency_kwh_per_km = 0.15  # Highway driving
        self.ac_penalty_percent = 15  # AC reduces range by 15%
        
    async def initialize(self):
        """Initialize Redis connection"""
        self.redis = await aioredis.from_url(self.redis_url, decode_responses=True)
        logger.info("Electric Vehicle Integration initialized")
    
    async def monitor_battery_realtime(
        self,
        vehicle_id: int,
        current_battery_percent: float,
        location_lat: float,
        location_lng: float
    ) -> Dict:
        """
        Monitor battery status and provide intelligent alerts
        
        Returns:
        - Battery status
        - Range estimate
        - Nearest charging stations
        - Alerts/recommendations
        """
        try:
            # Get vehicle details
            ev_vehicle = await self._get_ev_vehicle(vehicle_id)
            
            if not ev_vehicle:
                return {"error": "Vehicle not found or not an EV"}
            
            # Update current state
            ev_vehicle.current_battery_percent = current_battery_percent
            ev_vehicle.current_battery_kwh = (current_battery_percent / 100) * ev_vehicle.battery_capacity_kwh
            ev_vehicle.location_lat = location_lat
            ev_vehicle.location_lng = location_lng
            ev_vehicle.last_updated = datetime.utcnow()
            
            # Calculate current range
            range_km = await self._calculate_realistic_range(ev_vehicle)
            ev_vehicle.range_km = range_km
            
            # Determine battery status
            battery_status = self._get_battery_status(current_battery_percent)
            
            # Check if charging needed
            needs_charging = current_battery_percent < self.low_battery_threshold
            
            # Find nearest charging stations
            nearest_stations = []
            if needs_charging or current_battery_percent < 50:
                nearest_stations = await self._find_nearest_charging_stations(
                    latitude=location_lat,
                    longitude=location_lng,
                    vehicle=ev_vehicle,
                    max_distance_km=20
                )
            
            # Generate alerts
            alerts = await self._generate_battery_alerts(
                ev_vehicle=ev_vehicle,
                nearest_stations=nearest_stations
            )
            
            # Cache status
            await self._cache_ev_status(vehicle_id, {
                "battery_percent": current_battery_percent,
                "range_km": range_km,
                "status": battery_status.value,
                "alerts": alerts
            })
            
            # Send push notification if critical
            if battery_status == EVBatteryStatus.CRITICAL:
                await self._send_critical_battery_alert(
                    driver_id=ev_vehicle.driver_id,
                    battery_percent=current_battery_percent,
                    nearest_station=nearest_stations[0] if nearest_stations else None
                )
            
            return {
                "vehicle_id": vehicle_id,
                "battery_percent": current_battery_percent,
                "battery_kwh": ev_vehicle.current_battery_kwh,
                "range_km": round(range_km, 1),
                "battery_status": battery_status.value,
                "needs_charging": needs_charging,
                "nearest_charging_stations": [
                    self._serialize_charging_station(station)
                    for station in nearest_stations[:5]
                ],
                "alerts": alerts,
                "last_updated": ev_vehicle.last_updated.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error monitoring battery: {e}", exc_info=True)
            raise
    
    async def optimize_ride_for_range(
        self,
        vehicle_id: int,
        pickup_lat: float,
        pickup_lng: float,
        dropoff_lat: float,
        dropoff_lng: float
    ) -> RangeOptimization:
        """
        Optimize ride assignment for EV range
        
        Checks:
        - Can vehicle complete ride?
        - Does it need charging before/after?
        - What's the optimal charging strategy?
        """
        try:
            # Get vehicle
            ev_vehicle = await self._get_ev_vehicle(vehicle_id)
            
            # Calculate distances
            distance_to_pickup = await self._calculate_distance(
                ev_vehicle.location_lat, ev_vehicle.location_lng,
                pickup_lat, pickup_lng
            )
            
            ride_distance = await self._calculate_distance(
                pickup_lat, pickup_lng,
                dropoff_lat, dropoff_lng
            )
            
            total_distance = distance_to_pickup + ride_distance
            
            # Calculate required energy
            required_kwh = total_distance * self.city_efficiency_kwh_per_km
            required_percent = (required_kwh / ev_vehicle.battery_capacity_kwh) * 100
            
            # Add safety buffer (20%)
            required_percent_with_buffer = required_percent * 1.2
            
            # Check if current battery is sufficient
            is_sufficient = ev_vehicle.current_battery_percent >= required_percent_with_buffer
            
            # Find charging station if needed
            nearest_station = None
            estimated_cost = 0
            estimated_time = 0
            
            if not is_sufficient:
                # Find station along route
                stations = await self._find_charging_stations_along_route(
                    start_lat=ev_vehicle.location_lat,
                    start_lng=ev_vehicle.location_lng,
                    end_lat=dropoff_lat,
                    end_lng=dropoff_lng,
                    vehicle=ev_vehicle
                )
                
                if stations:
                    nearest_station = stations[0]
                    
                    # Calculate charging needed
                    charge_needed_percent = required_percent_with_buffer - ev_vehicle.current_battery_percent
                    charge_needed_kwh = (charge_needed_percent / 100) * ev_vehicle.battery_capacity_kwh
                    
                    # Estimate cost and time
                    estimated_cost = charge_needed_kwh * nearest_station.cost_per_kwh
                    estimated_time = int((charge_needed_kwh / nearest_station.power_kw) * 60)
            
            # Calculate carbon savings vs ICE vehicle
            carbon_savings = await self._calculate_carbon_savings(
                distance_km=ride_distance,
                is_green_energy=nearest_station.is_green_energy if nearest_station else False
            )
            
            optimization = RangeOptimization(
                current_range_km=ev_vehicle.range_km,
                required_range_km=total_distance,
                is_sufficient=is_sufficient,
                nearest_charging_station=nearest_station,
                recommended_charge_percent=int(required_percent_with_buffer),
                estimated_cost=estimated_cost,
                estimated_time_minutes=estimated_time,
                route_optimization={
                    "distance_to_pickup_km": round(distance_to_pickup, 2),
                    "ride_distance_km": round(ride_distance, 2),
                    "total_distance_km": round(total_distance, 2),
                    "energy_required_kwh": round(required_kwh, 2)
                },
                carbon_savings_vs_ice=round(carbon_savings, 2)
            )
            
            logger.info(
                f"Range optimization for vehicle {vehicle_id}: "
                f"Range {ev_vehicle.range_km:.1f}km, Required {total_distance:.1f}km, "
                f"Sufficient: {is_sufficient}"
            )
            
            return optimization
            
        except Exception as e:
            logger.error(f"Error optimizing ride for range: {e}", exc_info=True)
            raise
    
    async def recommend_charging_strategy(
        self,
        vehicle_id: int,
        target_battery_percent: int = 80
    ) -> Dict:
        """
        Recommend intelligent charging strategy
        
        Considers:
        - Battery health (don't charge to 100% regularly)
        - Cost optimization (charge when electricity is cheaper)
        - Green energy availability
        - Upcoming ride demand
        """
        try:
            ev_vehicle = await self._get_ev_vehicle(vehicle_id)
            
            # Find best charging stations
            stations = await self._find_nearest_charging_stations(
                latitude=ev_vehicle.location_lat,
                longitude=ev_vehicle.location_lng,
                vehicle=ev_vehicle,
                max_distance_km=10
            )
            
            if not stations:
                return {"error": "No charging stations found nearby"}
            
            # Rank stations by:
            # 1. Green energy (bonus)
            # 2. Cost per kWh
            # 3. Charging speed
            # 4. Distance
            
            ranked_stations = await self._rank_charging_stations(
                stations=stations,
                current_battery=ev_vehicle.current_battery_percent,
                target_battery=target_battery_percent,
                prioritize_green=True
            )
            
            best_station = ranked_stations[0]
            
            # Calculate charging details
            charge_needed_kwh = ((target_battery_percent - ev_vehicle.current_battery_percent) / 100) * ev_vehicle.battery_capacity_kwh
            
            # Charging time calculation (includes taper for battery health)
            if target_battery_percent <= 80:
                # Fast charging up to 80%
                charging_time_minutes = int((charge_needed_kwh / best_station.power_kw) * 60)
            else:
                # Slower charging 80-100% (taper)
                time_to_80 = int((((80 - ev_vehicle.current_battery_percent) / 100) * ev_vehicle.battery_capacity_kwh / best_station.power_kw) * 60)
                time_80_to_target = int((((target_battery_percent - 80) / 100) * ev_vehicle.battery_capacity_kwh / (best_station.power_kw * 0.5)) * 60)
                charging_time_minutes = time_to_80 + time_80_to_target
            
            total_cost = charge_needed_kwh * best_station.cost_per_kwh
            
            # Carbon savings
            carbon_savings = charge_needed_kwh * (0.5 if best_station.is_green_energy else 0.8)  # kg CO2 per kWh
            
            return {
                "recommended_station": self._serialize_charging_station(best_station),
                "charge_needed_kwh": round(charge_needed_kwh, 2),
                "estimated_time_minutes": charging_time_minutes,
                "estimated_cost": round(total_cost, 2),
                "carbon_savings_kg": round(carbon_savings, 2),
                "battery_health_tip": "Charging to 80% is optimal for battery longevity" if target_battery_percent <= 80 else "Charging to 100% should only be done before long trips",
                "alternative_stations": [
                    self._serialize_charging_station(s)
                    for s in ranked_stations[1:4]
                ]
            }
            
        except Exception as e:
            logger.error(f"Error recommending charging strategy: {e}", exc_info=True)
            raise
    
    async def calculate_ev_ride_pricing(
        self,
        vehicle_id: int,
        base_fare: float,
        distance_km: float
    ) -> Dict:
        """
        Calculate dynamic pricing for EV rides
        
        EV rides get:
        - 10% base discount (lower operating cost)
        - Additional 5% if charged with green energy
        - Surge pricing still applies
        """
        try:
            ev_vehicle = await self._get_ev_vehicle(vehicle_id)
            
            # Check if last charge was green energy
            last_charge_info = await self._get_last_charge_info(vehicle_id)
            is_green_energy = last_charge_info.get("is_green_energy", False)
            
            # Calculate discounts
            ev_discount = base_fare * (self.ev_discount_percent / 100)
            green_discount = base_fare * (self.green_energy_bonus / 100) if is_green_energy else 0
            
            total_discount = ev_discount + green_discount
            final_fare = base_fare - total_discount
            
            # Calculate customer savings vs ICE
            ice_fare = base_fare
            customer_savings = total_discount
            
            # Calculate carbon footprint
            carbon_footprint = await self._calculate_carbon_savings(
                distance_km=distance_km,
                is_green_energy=is_green_energy
            )
            
            return {
                "base_fare": round(base_fare, 2),
                "ev_discount": round(ev_discount, 2),
                "green_energy_discount": round(green_discount, 2),
                "total_discount": round(total_discount, 2),
                "final_fare": round(final_fare, 2),
                "customer_savings": round(customer_savings, 2),
                "carbon_savings_kg": round(carbon_footprint, 2),
                "is_green_energy_charged": is_green_energy,
                "savings_message": f"Save ₹{total_discount:.0f} & {carbon_footprint:.1f}kg CO2 with EV!"
            }
            
        except Exception as e:
            logger.error(f"Error calculating EV pricing: {e}", exc_info=True)
            raise
    
    async def _calculate_realistic_range(self, ev_vehicle: EVVehicle) -> float:
        """Calculate realistic range considering various factors"""
        
        # Base range from battery
        base_range = (ev_vehicle.current_battery_kwh / self.city_efficiency_kwh_per_km)
        
        # Apply AC penalty (15% reduction in Indian summer)
        range_with_ac = base_range * (1 - (self.ac_penalty_percent / 100))
        
        # Apply battery degradation (assume 5% degradation per year for vehicles >1 year old)
        vehicle_age = datetime.utcnow().year - ev_vehicle.year
        if vehicle_age > 1:
            degradation_factor = 1 - (min(vehicle_age, 8) * 0.05)
            range_with_ac *= degradation_factor
        
        # Safety buffer (10%)
        realistic_range = range_with_ac * 0.9
        
        return max(0, realistic_range)
    
    def _get_battery_status(self, battery_percent: float) -> EVBatteryStatus:
        """Determine battery status level"""
        
        if battery_percent < 15:
            return EVBatteryStatus.CRITICAL
        elif battery_percent < 30:
            return EVBatteryStatus.LOW
        elif battery_percent < 60:
            return EVBatteryStatus.MEDIUM
        elif battery_percent < 80:
            return EVBatteryStatus.GOOD
        else:
            return EVBatteryStatus.FULL
    
    async def _find_nearest_charging_stations(
        self,
        latitude: float,
        longitude: float,
        vehicle: EVVehicle,
        max_distance_km: float = 20
    ) -> List[ChargingStation]:
        """Find nearest charging stations compatible with vehicle"""
        
        # TODO: Query real charging station database
        # For now, return mock data
        
        # Simulate charging stations
        stations = [
            ChargingStation(
                station_id="CS001",
                name="Navigate Charging Hub - Koramangala",
                latitude=latitude + 0.01,
                longitude=longitude + 0.01,
                available_ports=3,
                total_ports=4,
                charging_speed=ChargingSpeed.FAST,
                power_kw=50,
                cost_per_kwh=12.5,
                distance_km=2.3,
                estimated_charging_time_minutes=45,
                is_green_energy=True,
                operator="Navigate Energy",
                real_time_availability=True
            ),
            ChargingStation(
                station_id="CS002",
                name="Shell Recharge - MG Road",
                latitude=latitude + 0.02,
                longitude=longitude - 0.01,
                available_ports=2,
                total_ports=6,
                charging_speed=ChargingSpeed.RAPID,
                power_kw=150,
                cost_per_kwh=15.0,
                distance_km=4.1,
                estimated_charging_time_minutes=20,
                is_green_energy=False,
                operator="Shell",
                real_time_availability=True
            )
        ]
        
        # Filter by distance
        nearby_stations = [s for s in stations if s.distance_km <= max_distance_km]
        
        # Sort by distance
        nearby_stations.sort(key=lambda s: s.distance_km)
        
        return nearby_stations
    
    async def _find_charging_stations_along_route(
        self,
        start_lat: float,
        start_lng: float,
        end_lat: float,
        end_lng: float,
        vehicle: EVVehicle
    ) -> List[ChargingStation]:
        """Find charging stations along route"""
        
        # TODO: Implement route-based station search
        
        # For now, return stations near midpoint
        mid_lat = (start_lat + end_lat) / 2
        mid_lng = (start_lng + end_lng) / 2
        
        return await self._find_nearest_charging_stations(mid_lat, mid_lng, vehicle)
    
    async def _rank_charging_stations(
        self,
        stations: List[ChargingStation],
        current_battery: float,
        target_battery: float,
        prioritize_green: bool = True
    ) -> List[ChargingStation]:
        """Rank charging stations by multiple factors"""
        
        scored_stations = []
        
        for station in stations:
            score = 0
            
            # Green energy bonus
            if prioritize_green and station.is_green_energy:
                score += 30
            
            # Cost factor (lower is better)
            cost_score = max(0, 20 - (station.cost_per_kwh - 10) * 2)
            score += cost_score
            
            # Speed factor (faster is better)
            speed_score = min(30, station.power_kw / 5)
            score += speed_score
            
            # Distance penalty (closer is better)
            distance_score = max(0, 20 - station.distance_km * 2)
            score += distance_score
            
            # Availability bonus
            if station.available_ports > 0:
                score += 10
            
            scored_stations.append((station, score))
        
        # Sort by score (descending)
        scored_stations.sort(key=lambda x: x[1], reverse=True)
        
        return [station for station, score in scored_stations]
    
    async def _calculate_distance(
        self,
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float
    ) -> float:
        """Calculate distance using Haversine formula"""
        
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth radius in km
        
        lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c
    
    async def _calculate_carbon_savings(
        self,
        distance_km: float,
        is_green_energy: bool
    ) -> float:
        """Calculate carbon savings vs ICE vehicle"""
        
        # ICE vehicle emissions: ~0.15 kg CO2 per km
        ice_emissions = distance_km * 0.15
        
        if is_green_energy:
            # Green energy: near-zero emissions
            ev_emissions = 0.02 * distance_km
        else:
            # Grid electricity in India: ~0.7 kg CO2 per kWh
            # EV efficiency: 0.18 kWh/km
            ev_emissions = distance_km * 0.18 * 0.7
        
        savings = ice_emissions - ev_emissions
        
        return max(0, savings)
    
    async def _generate_battery_alerts(
        self,
        ev_vehicle: EVVehicle,
        nearest_stations: List[ChargingStation]
    ) -> List[str]:
        """Generate intelligent battery alerts"""
        
        alerts = []
        
        battery_percent = ev_vehicle.current_battery_percent
        range_km = ev_vehicle.range_km
        
        if battery_percent < self.critical_battery_threshold:
            if nearest_stations:
                station = nearest_stations[0]
                alerts.append(
                    f"🚨 CRITICAL: Battery at {battery_percent:.0f}%. "
                    f"Nearest charging station: {station.name} ({station.distance_km:.1f}km away)"
                )
            else:
                alerts.append(
                    f"🚨 CRITICAL: Battery at {battery_percent:.0f}%. "
                    f"No charging stations found nearby. Please charge immediately!"
                )
        
        elif battery_percent < self.low_battery_threshold:
            alerts.append(
                f"⚠️ LOW BATTERY: {battery_percent:.0f}% remaining ({range_km:.0f}km range). "
                f"Consider charging soon."
            )
        
        # Range-based alerts
        if range_km < 20:
            alerts.append(
                f"📍 Limited range: Only {range_km:.0f}km remaining. "
                f"Accept rides within {range_km * 0.5:.0f}km radius only."
            )
        
        return alerts
    
    async def _send_critical_battery_alert(
        self,
        driver_id: int,
        battery_percent: float,
        nearest_station: Optional[ChargingStation]
    ):
        """Send push notification for critical battery"""
        
        # TODO: Integrate with communications-service
        
        logger.warning(
            f"CRITICAL BATTERY ALERT for driver {driver_id}: {battery_percent:.0f}%"
        )
    
    async def _get_ev_vehicle(self, vehicle_id: int) -> Optional[EVVehicle]:
        """Get EV vehicle from database"""
        
        # TODO: Query database
        # For now, return mock EV
        
        return EVVehicle(
            vehicle_id=vehicle_id,
            driver_id=1001,
            make="Tata",
            model="Nexon EV Max",
            year=2024,
            battery_capacity_kwh=40.5,
            current_battery_percent=45.0,
            current_battery_kwh=18.225,
            range_km=150.0,
            charging_port_type="CCS",
            max_charging_power_kw=50,
            location_lat=12.9716,
            location_lng=77.5946,
            last_updated=datetime.utcnow()
        )
    
    async def _get_last_charge_info(self, vehicle_id: int) -> Dict:
        """Get info about last charging session"""
        
        # TODO: Query charging history
        
        return {
            "is_green_energy": True,
            "timestamp": datetime.utcnow() - timedelta(hours=2),
            "station_id": "CS001",
            "kwh_charged": 25.5
        }
    
    async def _cache_ev_status(self, vehicle_id: int, status: Dict):
        """Cache EV status in Redis"""
        
        cache_key = f"ev_status:{vehicle_id}"
        await self.redis.setex(cache_key, 300, json.dumps(status))
    
    def _serialize_charging_station(self, station: ChargingStation) -> Dict:
        """Serialize charging station for API response"""
        
        return {
            "station_id": station.station_id,
            "name": station.name,
            "location": {
                "latitude": station.latitude,
                "longitude": station.longitude
            },
            "available_ports": station.available_ports,
            "total_ports": station.total_ports,
            "charging_speed": station.charging_speed.value,
            "power_kw": station.power_kw,
            "cost_per_kwh": station.cost_per_kwh,
            "distance_km": round(station.distance_km, 2),
            "estimated_time_minutes": station.estimated_charging_time_minutes,
            "is_green_energy": station.is_green_energy,
            "operator": station.operator
        }

"""
Live Simulation Engine - Continuous Driver & Booking Simulation

Generates realistic simulation data with:
- 250+ drivers across 3 major cities (Bangalore, Mumbai, Hyderabad)
- 600+ passenger bookings in continuous loop
- Real-time status updates matching production data format

IMPORTANT: Only active when ENV != 'prod'
Automatically disabled in production - real data used instead.
"""

from __future__ import annotations

import asyncio
import os
import random
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any
import threading


class DriverStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    ON_TRIP = "on_trip"
    ARRIVING = "arriving"
    WAITING_PICKUP = "waiting_pickup"


class BookingStatus(str, Enum):
    SEARCHING = "searching"
    DRIVER_ASSIGNED = "driver_assigned"
    DRIVER_ARRIVING = "driver_arriving"
    ARRIVED_PICKUP = "arrived_pickup"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class VehicleType(str, Enum):
    AUTO = "auto"
    MINI = "mini"
    SEDAN = "sedan"
    SUV = "suv"
    PREMIUM = "premium"


@dataclass
class SimulatedDriver:
    driver_id: str
    name: str
    phone: str
    city: str
    vehicle_type: VehicleType
    vehicle_number: str
    status: DriverStatus
    lat: float
    lng: float
    rating: float
    total_trips: int
    earnings_today: float
    current_booking_id: Optional[str] = None
    last_updated: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "status": self.status.value,
            "vehicle_type": self.vehicle_type.value,
        }


@dataclass
class SimulatedBooking:
    booking_id: str
    customer_id: str
    customer_name: str
    customer_phone: str
    city: str
    pickup_lat: float
    pickup_lng: float
    pickup_address: str
    drop_lat: float
    drop_lng: float
    drop_address: str
    vehicle_type: VehicleType
    status: BookingStatus
    fare_estimate: float
    distance_km: float
    duration_min: int
    driver_id: Optional[str] = None
    driver_name: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    surge_multiplier: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "status": self.status.value,
            "vehicle_type": self.vehicle_type.value,
        }


# City configurations with coordinates
CITY_CONFIG = {
    "Bangalore": {
        "state": "Karnataka",
        "center_lat": 12.9716,
        "center_lng": 77.5946,
        "radius": 0.15,
        "driver_count": 90,
        "booking_rate_per_min": 8,
        "areas": [
            "Koramangala", "Indiranagar", "Whitefield", "Electronic City",
            "HSR Layout", "Marathahalli", "Jayanagar", "Malleshwaram",
            "BTM Layout", "Bannerghatta Road", "MG Road", "Brigade Road"
        ]
    },
    "Mumbai": {
        "state": "Maharashtra",
        "center_lat": 19.0760,
        "center_lng": 72.8777,
        "radius": 0.18,
        "driver_count": 85,
        "booking_rate_per_min": 9,
        "areas": [
            "Andheri", "Bandra", "Juhu", "Powai", "Worli", "Lower Parel",
            "Dadar", "Kurla", "Thane", "Navi Mumbai", "Colaba", "Marine Drive"
        ]
    },
    "Hyderabad": {
        "state": "Telangana",
        "center_lat": 17.3850,
        "center_lng": 78.4867,
        "radius": 0.14,
        "driver_count": 80,
        "booking_rate_per_min": 7,
        "areas": [
            "Hitech City", "Gachibowli", "Madhapur", "Banjara Hills",
            "Jubilee Hills", "Secunderabad", "Ameerpet", "Kukatpally",
            "LB Nagar", "Dilsukhnagar", "Begumpet", "KPHB"
        ]
    }
}

# Indian first names and last names for realistic data
FIRST_NAMES = [
    "Rahul", "Priya", "Amit", "Sneha", "Vikram", "Anjali", "Suresh", "Kavitha",
    "Rajesh", "Deepa", "Arun", "Lakshmi", "Kiran", "Meera", "Sanjay", "Pooja",
    "Venkat", "Divya", "Manoj", "Swathi", "Ravi", "Nandini", "Prakash", "Shruthi"
]

LAST_NAMES = [
    "Sharma", "Reddy", "Patel", "Kumar", "Singh", "Rao", "Nair", "Iyer",
    "Gupta", "Verma", "Joshi", "Menon", "Pillai", "Naidu", "Hegde", "Shetty"
]


class LiveSimulationEngine:
    """
    Continuous simulation engine for realistic driver and booking data.
    
    Features:
    - 250+ drivers across 3 cities
    - 600+ bookings in continuous loop
    - Real-time status transitions
    - Matches production data format exactly
    """
    
    def __init__(self):
        self.env = os.getenv("ENV", "dev")
        self.is_production = self.env == "prod"
        
        if self.is_production:
            print("⚠️ Live Simulation DISABLED in production - using real data")
            return
        
        self.drivers: Dict[str, SimulatedDriver] = {}
        self.bookings: Dict[str, SimulatedBooking] = {}
        self.completed_bookings: List[SimulatedBooking] = []
        
        self._running = False
        self._lock = threading.Lock()
        self._initialized = False
        
        print("🚀 Live Simulation Engine initialized (DEV MODE)")
    
    def initialize(self):
        """Initialize drivers for all cities."""
        if self.is_production or self._initialized:
            return
        
        with self._lock:
            for city, config in CITY_CONFIG.items():
                self._create_drivers_for_city(city, config)
            
            self._initialized = True
            print(f"✅ Initialized {len(self.drivers)} drivers across 3 cities")
    
    def _create_drivers_for_city(self, city: str, config: Dict):
        """Create drivers for a specific city."""
        for i in range(config["driver_count"]):
            driver_id = f"DRV-{city[:3].upper()}-{str(uuid.uuid4())[:8]}"
            
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            
            lat = config["center_lat"] + random.uniform(-config["radius"], config["radius"])
            lng = config["center_lng"] + random.uniform(-config["radius"], config["radius"])
            
            vehicle_type = random.choices(
                list(VehicleType),
                weights=[0.25, 0.30, 0.25, 0.12, 0.08]
            )[0]
            
            state_code = "KA" if city == "Bangalore" else "MH" if city == "Mumbai" else "TS"
            vehicle_number = f"{state_code}{random.randint(1,99):02d}{random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}{random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}{random.randint(1000,9999)}"
            
            status = random.choices(
                [DriverStatus.ONLINE, DriverStatus.ON_TRIP, DriverStatus.OFFLINE],
                weights=[0.5, 0.35, 0.15]
            )[0]
            
            driver = SimulatedDriver(
                driver_id=driver_id,
                name=f"{first_name} {last_name}",
                phone=f"+91{random.randint(7000000000, 9999999999)}",
                city=city,
                vehicle_type=vehicle_type,
                vehicle_number=vehicle_number,
                status=status,
                lat=lat,
                lng=lng,
                rating=round(random.uniform(3.8, 5.0), 1),
                total_trips=random.randint(50, 5000),
                earnings_today=round(random.uniform(0, 2500), 2),
            )
            
            self.drivers[driver_id] = driver
    
    def _generate_booking(self, city: str) -> SimulatedBooking:
        """Generate a new booking for a city."""
        config = CITY_CONFIG[city]
        
        booking_id = f"BK-{city[:3].upper()}-{str(uuid.uuid4())[:8]}"
        customer_id = f"CUS-{str(uuid.uuid4())[:8]}"
        
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        
        pickup_area = random.choice(config["areas"])
        drop_area = random.choice([a for a in config["areas"] if a != pickup_area])
        
        pickup_lat = config["center_lat"] + random.uniform(-config["radius"], config["radius"])
        pickup_lng = config["center_lng"] + random.uniform(-config["radius"], config["radius"])
        drop_lat = config["center_lat"] + random.uniform(-config["radius"], config["radius"])
        drop_lng = config["center_lng"] + random.uniform(-config["radius"], config["radius"])
        
        distance = random.uniform(2, 25)
        duration = int(distance * random.uniform(2.5, 4.5))
        
        vehicle_type = random.choices(
            list(VehicleType),
            weights=[0.30, 0.30, 0.22, 0.10, 0.08]
        )[0]
        
        base_fare = {
            VehicleType.AUTO: 30,
            VehicleType.MINI: 50,
            VehicleType.SEDAN: 80,
            VehicleType.SUV: 120,
            VehicleType.PREMIUM: 180,
        }[vehicle_type]
        
        per_km = {
            VehicleType.AUTO: 12,
            VehicleType.MINI: 14,
            VehicleType.SEDAN: 16,
            VehicleType.SUV: 20,
            VehicleType.PREMIUM: 28,
        }[vehicle_type]
        
        hour = datetime.now().hour
        surge = 1.0
        if 8 <= hour <= 10 or 18 <= hour <= 21:
            surge = random.uniform(1.1, 1.8)
        
        fare = round((base_fare + distance * per_km) * surge, 2)
        
        return SimulatedBooking(
            booking_id=booking_id,
            customer_id=customer_id,
            customer_name=f"{first_name} {last_name}",
            customer_phone=f"+91{random.randint(7000000000, 9999999999)}",
            city=city,
            pickup_lat=pickup_lat,
            pickup_lng=pickup_lng,
            pickup_address=f"{random.randint(1,999)}, {pickup_area}, {city}",
            drop_lat=drop_lat,
            drop_lng=drop_lng,
            drop_address=f"{random.randint(1,999)}, {drop_area}, {city}",
            vehicle_type=vehicle_type,
            status=BookingStatus.SEARCHING,
            fare_estimate=fare,
            distance_km=round(distance, 1),
            duration_min=duration,
            surge_multiplier=surge,
        )
    
    def _update_booking_lifecycle(self):
        """Progress bookings through their lifecycle."""
        with self._lock:
            bookings_to_remove = []
            
            for booking_id, booking in self.bookings.items():
                elapsed = time.time() - booking.created_at
                
                if booking.status == BookingStatus.SEARCHING:
                    if elapsed > random.uniform(5, 15):
                        available_drivers = [
                            d for d in self.drivers.values()
                            if d.city == booking.city
                            and d.status == DriverStatus.ONLINE
                            and d.vehicle_type == booking.vehicle_type
                        ]
                        
                        if available_drivers:
                            driver = random.choice(available_drivers)
                            booking.driver_id = driver.driver_id
                            booking.driver_name = driver.name
                            booking.status = BookingStatus.DRIVER_ASSIGNED
                            driver.status = DriverStatus.ARRIVING
                            driver.current_booking_id = booking_id
                        elif random.random() < 0.1:
                            booking.status = BookingStatus.CANCELLED
                            bookings_to_remove.append(booking_id)
                
                elif booking.status == BookingStatus.DRIVER_ASSIGNED:
                    if elapsed > random.uniform(8, 20):
                        booking.status = BookingStatus.DRIVER_ARRIVING
                
                elif booking.status == BookingStatus.DRIVER_ARRIVING:
                    if elapsed > random.uniform(15, 40):
                        booking.status = BookingStatus.ARRIVED_PICKUP
                        if booking.driver_id and booking.driver_id in self.drivers:
                            self.drivers[booking.driver_id].status = DriverStatus.WAITING_PICKUP
                
                elif booking.status == BookingStatus.ARRIVED_PICKUP:
                    if elapsed > random.uniform(20, 50):
                        booking.status = BookingStatus.IN_PROGRESS
                        booking.started_at = time.time()
                        if booking.driver_id and booking.driver_id in self.drivers:
                            self.drivers[booking.driver_id].status = DriverStatus.ON_TRIP
                
                elif booking.status == BookingStatus.IN_PROGRESS:
                    trip_duration = booking.duration_min * 60
                    if booking.started_at and (time.time() - booking.started_at) > trip_duration * random.uniform(0.8, 1.2):
                        booking.status = BookingStatus.COMPLETED
                        booking.completed_at = time.time()
                        
                        if booking.driver_id and booking.driver_id in self.drivers:
                            driver = self.drivers[booking.driver_id]
                            driver.status = DriverStatus.ONLINE
                            driver.current_booking_id = None
                            driver.total_trips += 1
                            driver.earnings_today += booking.fare_estimate * 0.8
                        
                        self.completed_bookings.append(booking)
                        bookings_to_remove.append(booking_id)
                        
                        if len(self.completed_bookings) > 1000:
                            self.completed_bookings = self.completed_bookings[-500:]
            
            for bid in bookings_to_remove:
                del self.bookings[bid]
    
    def _generate_new_bookings(self):
        """Generate new bookings based on city rates."""
        with self._lock:
            for city, config in CITY_CONFIG.items():
                current_city_bookings = sum(
                    1 for b in self.bookings.values()
                    if b.city == city and b.status != BookingStatus.COMPLETED
                )
                
                # Target 220+ bookings per city = 660+ total across 3 cities
                target_bookings = 220
                
                if current_city_bookings < target_bookings:
                    bookings_to_add = min(
                        config["booking_rate_per_min"] * 2,  # Double the rate to reach target faster
                        target_bookings - current_city_bookings
                    )
                    
                    for _ in range(bookings_to_add):
                        booking = self._generate_booking(city)
                        self.bookings[booking.booking_id] = booking
    
    def _update_driver_positions(self):
        """Slightly move driver positions for realism."""
        with self._lock:
            for driver in self.drivers.values():
                if driver.status in [DriverStatus.ONLINE, DriverStatus.ARRIVING]:
                    driver.lat += random.uniform(-0.001, 0.001)
                    driver.lng += random.uniform(-0.001, 0.001)
                    driver.last_updated = time.time()
    
    async def run_simulation_loop(self):
        """Main simulation loop - runs continuously."""
        if self.is_production:
            return
        
        self.initialize()
        self._running = True
        
        print("🔄 Starting continuous simulation loop...")
        
        while self._running:
            try:
                self._generate_new_bookings()
                self._update_booking_lifecycle()
                self._update_driver_positions()
                
                await asyncio.sleep(2)
                
            except Exception as e:
                print(f"❌ Simulation error: {e}")
                await asyncio.sleep(5)
    
    def stop(self):
        """Stop the simulation loop."""
        self._running = False
    
    def get_city_stats(self, city: str) -> Dict[str, Any]:
        """Get statistics for a specific city."""
        if self.is_production:
            return {"error": "Simulation disabled in production"}
        
        with self._lock:
            city_drivers = [d for d in self.drivers.values() if d.city == city]
            city_bookings = [b for b in self.bookings.values() if b.city == city]
            
            online_drivers = sum(1 for d in city_drivers if d.status == DriverStatus.ONLINE)
            on_trip_drivers = sum(1 for d in city_drivers if d.status == DriverStatus.ON_TRIP)
            
            active_bookings = sum(1 for b in city_bookings if b.status not in [BookingStatus.COMPLETED, BookingStatus.CANCELLED])
            searching_bookings = sum(1 for b in city_bookings if b.status == BookingStatus.SEARCHING)
            in_progress_bookings = sum(1 for b in city_bookings if b.status == BookingStatus.IN_PROGRESS)
            
            return {
                "city": city,
                "state": CITY_CONFIG.get(city, {}).get("state", "Unknown"),
                "timestamp": time.time(),
                "is_simulation": True,
                "drivers": {
                    "total": len(city_drivers),
                    "online": online_drivers,
                    "on_trip": on_trip_drivers,
                    "offline": len(city_drivers) - online_drivers - on_trip_drivers,
                },
                "bookings": {
                    "active": active_bookings,
                    "searching": searching_bookings,
                    "in_progress": in_progress_bookings,
                    "completed_today": len([b for b in self.completed_bookings if b.city == city]),
                },
                "metrics": {
                    "avg_wait_time_min": round(random.uniform(3, 8), 1),
                    "avg_fare": round(sum(b.fare_estimate for b in city_bookings) / max(len(city_bookings), 1), 2),
                    "surge_active": any(b.surge_multiplier > 1.1 for b in city_bookings),
                    "demand_supply_ratio": round(active_bookings / max(online_drivers, 1), 2),
                }
            }
    
    def get_all_cities_stats(self) -> Dict[str, Any]:
        """Get statistics for all cities."""
        if self.is_production:
            return {"error": "Simulation disabled in production", "is_production": True}
        
        stats = {
            "timestamp": time.time(),
            "is_simulation": True,
            "environment": self.env,
            "cities": {},
            "totals": {
                "total_drivers": 0,
                "online_drivers": 0,
                "active_bookings": 0,
                "completed_today": 0,
            }
        }
        
        for city in CITY_CONFIG.keys():
            city_stats = self.get_city_stats(city)
            stats["cities"][city] = city_stats
            
            stats["totals"]["total_drivers"] += city_stats["drivers"]["total"]
            stats["totals"]["online_drivers"] += city_stats["drivers"]["online"]
            stats["totals"]["active_bookings"] += city_stats["bookings"]["active"]
            stats["totals"]["completed_today"] += city_stats["bookings"]["completed_today"]
        
        return stats
    
    def get_drivers_list(self, city: Optional[str] = None, limit: int = 50) -> List[Dict]:
        """Get list of drivers."""
        if self.is_production:
            return []
        
        with self._lock:
            drivers = list(self.drivers.values())
            if city:
                drivers = [d for d in drivers if d.city == city]
            
            drivers = sorted(drivers, key=lambda d: d.last_updated, reverse=True)[:limit]
            return [d.to_dict() for d in drivers]
    
    def get_bookings_list(self, city: Optional[str] = None, status: Optional[str] = None, limit: int = 50) -> List[Dict]:
        """Get list of bookings."""
        if self.is_production:
            return []
        
        with self._lock:
            bookings = list(self.bookings.values())
            if city:
                bookings = [b for b in bookings if b.city == city]
            if status:
                bookings = [b for b in bookings if b.status.value == status]
            
            bookings = sorted(bookings, key=lambda b: b.created_at, reverse=True)[:limit]
            return [b.to_dict() for b in bookings]


# Global simulation engine instance
_simulation_engine: Optional[LiveSimulationEngine] = None


def get_simulation_engine() -> LiveSimulationEngine:
    """Get or create the global simulation engine."""
    global _simulation_engine
    if _simulation_engine is None:
        _simulation_engine = LiveSimulationEngine()
    return _simulation_engine


def is_simulation_mode() -> bool:
    """Check if running in simulation mode."""
    return os.getenv("ENV", "dev") != "prod"

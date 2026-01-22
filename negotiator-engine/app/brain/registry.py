"""
Matter Registry - Vehicle & Capacity Database

The physics of the fleet: vehicle types, capacities, and state management.
Optimized for real-time capacity checks and shared ride entanglement.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


class VehicleType(str, Enum):
    """Fleet vehicle types with default capacities."""
    BIKE = "bike"       # Cap: 1
    AUTO = "auto"       # Cap: 3
    SEDAN = "sedan"     # Cap: 4
    SUV = "suv"         # Cap: 6
    MINI_BUS = "mini_bus"  # Cap: 12
    BUS_AC = "bus_ac"   # Cap: 40


class VehicleStatus(str, Enum):
    """Vehicle availability status for matching."""
    OFFLINE = "OFFLINE"
    AVAILABLE = "AVAILABLE"  # No passengers, ready for new ride
    PARTIAL = "PARTIAL"      # Has passengers, can accept shared rides
    FULL = "FULL"            # At capacity, no more passengers
    EN_ROUTE = "EN_ROUTE"    # Heading to pickup (not available for new)
    MAINTENANCE = "MAINTENANCE"


@dataclass(frozen=True)
class VehicleCapacity:
    """Immutable capacity configuration per vehicle type."""
    vehicle_type: VehicleType
    max_seats: int
    max_stops: int = 4
    luggage_capacity_kg: float = 20.0
    wheelchair_accessible: bool = False
    
    @classmethod
    def default_for(cls, vehicle_type: VehicleType) -> "VehicleCapacity":
        """Get default capacity config for vehicle type."""
        defaults = {
            VehicleType.BIKE: cls(VehicleType.BIKE, max_seats=1, max_stops=1, luggage_capacity_kg=5.0),
            VehicleType.AUTO: cls(VehicleType.AUTO, max_seats=3, max_stops=3, luggage_capacity_kg=15.0),
            VehicleType.SEDAN: cls(VehicleType.SEDAN, max_seats=4, max_stops=4, luggage_capacity_kg=30.0),
            VehicleType.SUV: cls(VehicleType.SUV, max_seats=6, max_stops=5, luggage_capacity_kg=50.0),
            VehicleType.MINI_BUS: cls(VehicleType.MINI_BUS, max_seats=12, max_stops=8, luggage_capacity_kg=100.0),
            VehicleType.BUS_AC: cls(VehicleType.BUS_AC, max_seats=40, max_stops=15, luggage_capacity_kg=200.0, wheelchair_accessible=True),
        }
        return defaults.get(vehicle_type, cls(vehicle_type, max_seats=3, max_stops=3))


@dataclass
class RouteStop:
    """A stop in the vehicle's current route vector."""
    stop_id: str
    rider_id: str
    lat: float
    lon: float
    address: Optional[str] = None
    stop_type: str = "pickup"  # pickup | dropoff
    passengers: int = 1
    eta_min: float = 0.0
    sequence: int = 0


class VehicleState(BaseModel):
    """
    Real-time vehicle state for matching and dispatch.
    
    Tracks capacity, route vector, and operational metrics.
    """
    driver_id: str = Field(min_length=1)
    vehicle_type: VehicleType = Field(default=VehicleType.AUTO)
    
    max_capacity: int = Field(default=3, ge=1, le=50)
    current_passengers: int = Field(default=0, ge=0)
    current_stops: List[Dict[str, Any]] = Field(default_factory=list)
    
    status: VehicleStatus = Field(default=VehicleStatus.AVAILABLE)
    
    lat: float = Field(default=0.0, ge=-90.0, le=90.0)
    lon: float = Field(default=0.0, ge=-180.0, le=180.0)
    heading_degrees: float = Field(default=0.0, ge=0.0, le=360.0)
    speed_kmh: float = Field(default=0.0, ge=0.0, le=200.0)
    
    fuel_percent: float = Field(default=100.0, ge=0.0, le=100.0)
    fuel_type: str = Field(default="petrol")
    ev_range_km: Optional[float] = Field(default=None, ge=0.0)
    
    odometer_km: float = Field(default=0.0, ge=0.0)
    vehicle_age_months: int = Field(default=0, ge=0)
    last_service_km: float = Field(default=0.0, ge=0.0)
    
    last_updated_epoch: int = Field(default=0, ge=0)
    
    accepts_shared: bool = Field(default=True)
    max_detour_percent: float = Field(default=15.0, ge=0.0, le=50.0)

    def available_seats(self) -> int:
        """Seats available for new passengers."""
        return max(0, self.max_capacity - self.current_passengers)

    def available_stops(self) -> int:
        """Stop slots available in route vector."""
        capacity = VehicleCapacity.default_for(self.vehicle_type)
        return max(0, capacity.max_stops - len(self.current_stops))

    def can_accept_passengers(self, requested_seats: int) -> bool:
        """Check if vehicle can accept N passengers."""
        return self.available_seats() >= requested_seats

    def update_status(self) -> VehicleStatus:
        """Compute status from current state."""
        if self.current_passengers >= self.max_capacity:
            self.status = VehicleStatus.FULL
        elif self.current_passengers > 0:
            self.status = VehicleStatus.PARTIAL
        elif self.status not in (VehicleStatus.OFFLINE, VehicleStatus.MAINTENANCE):
            self.status = VehicleStatus.AVAILABLE
        return self.status

    def add_stop(self, stop: Dict[str, Any], passengers: int = 1) -> bool:
        """
        Add stop to route vector.
        
        Returns True if successful, False if capacity exceeded.
        """
        if not self.can_accept_passengers(passengers):
            return False
        if self.available_stops() <= 0:
            return False
        
        stop["sequence"] = len(self.current_stops)
        self.current_stops.append(stop)
        self.current_passengers += passengers
        self.update_status()
        return True

    def remove_stop(self, stop_id: str, passengers: int = 1) -> bool:
        """Remove stop from route vector (after dropoff)."""
        original_len = len(self.current_stops)
        self.current_stops = [s for s in self.current_stops if s.get("stop_id") != stop_id]
        
        if len(self.current_stops) < original_len:
            self.current_passengers = max(0, self.current_passengers - passengers)
            for i, stop in enumerate(self.current_stops):
                stop["sequence"] = i
            self.update_status()
            return True
        return False


def can_entangle(vehicle: VehicleState, requested_seats: int) -> bool:
    """
    Check if vehicle can be "entangled" with a new rider.
    
    Entanglement = adding a rider to an existing shared ride.
    Returns True if:
    - Vehicle accepts shared rides
    - Sufficient capacity (max - current >= requested)
    - Route vector has stop slots available
    - Vehicle is not offline/maintenance
    
    Args:
        vehicle: Current vehicle state
        requested_seats: Number of seats needed
        
    Returns:
        True if entanglement is possible
    """
    if vehicle.status in (VehicleStatus.OFFLINE, VehicleStatus.MAINTENANCE, VehicleStatus.FULL):
        return False
    
    if not vehicle.accepts_shared:
        return False
    
    if vehicle.available_seats() < requested_seats:
        return False
    
    if vehicle.available_stops() < 2:  # Need pickup + dropoff slots
        return False
    
    if vehicle.fuel_percent < 10.0:
        return False
    
    return True


def get_available_capacity(vehicle: VehicleState) -> Dict[str, Any]:
    """
    Get detailed capacity info for a vehicle.
    
    Returns:
        Dict with seats, stops, and constraints info
    """
    capacity_config = VehicleCapacity.default_for(vehicle.vehicle_type)
    
    return {
        "driver_id": vehicle.driver_id,
        "vehicle_type": vehicle.vehicle_type.value,
        "status": vehicle.status.value,
        "max_capacity": vehicle.max_capacity,
        "current_passengers": vehicle.current_passengers,
        "available_seats": vehicle.available_seats(),
        "max_stops": capacity_config.max_stops,
        "current_stops": len(vehicle.current_stops),
        "available_stops": vehicle.available_stops(),
        "fuel_percent": vehicle.fuel_percent,
        "accepts_shared": vehicle.accepts_shared,
        "can_entangle": can_entangle(vehicle, 1),
        "location": {
            "lat": vehicle.lat,
            "lon": vehicle.lon,
            "heading": vehicle.heading_degrees,
            "speed_kmh": vehicle.speed_kmh,
        },
    }


def compute_optimal_stop_sequence(
    current_stops: List[Dict[str, Any]],
    new_pickup: Dict[str, Any],
    new_dropoff: Dict[str, Any],
    driver_lat: float,
    driver_lon: float,
) -> Tuple[List[Dict[str, Any]], float]:
    """
    Compute optimal stop sequence minimizing total detour.
    
    Uses insertion heuristic for real-time performance.
    O(n²) where n = number of stops (typically < 10).
    
    Returns:
        Tuple of (optimized_stops, total_detour_km)
    """
    import math
    
    def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lam = math.radians(lon2 - lon1)
        a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
        return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))
    
    def route_distance(stops: List[Dict[str, Any]], start_lat: float, start_lon: float) -> float:
        if not stops:
            return 0.0
        total = haversine_km(start_lat, start_lon, stops[0]["lat"], stops[0]["lon"])
        for i in range(1, len(stops)):
            total += haversine_km(stops[i-1]["lat"], stops[i-1]["lon"], stops[i]["lat"], stops[i]["lon"])
        return total
    
    original_distance = route_distance(current_stops, driver_lat, driver_lon)
    
    best_sequence = None
    best_distance = float("inf")
    
    n = len(current_stops)
    for pickup_pos in range(n + 1):
        for dropoff_pos in range(pickup_pos + 1, n + 2):
            candidate = current_stops.copy()
            candidate.insert(pickup_pos, new_pickup)
            candidate.insert(dropoff_pos, new_dropoff)
            
            dist = route_distance(candidate, driver_lat, driver_lon)
            if dist < best_distance:
                best_distance = dist
                best_sequence = candidate
    
    if best_sequence is None:
        best_sequence = current_stops + [new_pickup, new_dropoff]
        best_distance = route_distance(best_sequence, driver_lat, driver_lon)
    
    for i, stop in enumerate(best_sequence):
        stop["sequence"] = i
    
    detour = best_distance - original_distance
    return best_sequence, max(0.0, detour)

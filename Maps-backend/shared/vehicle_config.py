"""
Vehicle Configuration - Cargo Capacity and Vehicle Specifications.

Stores manufacturer cargo volumes and capacity rules for luggage validation.
"""

from typing import Dict, Optional
from enum import Enum
from pydantic import BaseModel, Field


class VehicleType(str, Enum):
    """Vehicle type enumeration."""
    SUV = "SUV"
    SEDAN = "SEDAN"
    HATCHBACK = "HATCHBACK"
    AUTO = "AUTO"
    BIKE = "BIKE"


class VehicleCapacityConfig(BaseModel):
    """Vehicle capacity configuration."""
    manufacturer_capacity_liters: float = Field(..., description="Manufacturer cargo volume in liters")
    max_allowed_luggage_liters: float = Field(..., description="60% of manufacturer capacity")
    shared_ride_luggage_limit_kg: float = Field(..., description="Hard-cap for shared rides (5-7kg per passenger)")
    
    def __init__(self, manufacturer_capacity_liters: float, shared_ride_luggage_limit_kg: float = 7.0):
        max_allowed = manufacturer_capacity_liters * 0.60  # 60% Rule
        super().__init__(
            manufacturer_capacity_liters=manufacturer_capacity_liters,
            max_allowed_luggage_liters=max_allowed,
            shared_ride_luggage_limit_kg=shared_ride_luggage_limit_kg
        )


# Vehicle configuration database
VEHICLE_CONFIG: Dict[VehicleType, VehicleCapacityConfig] = {
    VehicleType.SUV: VehicleCapacityConfig(
        manufacturer_capacity_liters=600.0,  # Typical SUV trunk capacity
        shared_ride_luggage_limit_kg=7.0
    ),
    VehicleType.SEDAN: VehicleCapacityConfig(
        manufacturer_capacity_liters=450.0,  # Typical sedan trunk capacity
        shared_ride_luggage_limit_kg=5.0
    ),
    VehicleType.HATCHBACK: VehicleCapacityConfig(
        manufacturer_capacity_liters=300.0,  # Typical hatchback capacity
        shared_ride_luggage_limit_kg=5.0
    ),
    VehicleType.AUTO: VehicleCapacityConfig(
        manufacturer_capacity_liters=150.0,  # Auto rickshaw capacity
        shared_ride_luggage_limit_kg=3.0
    ),
    VehicleType.BIKE: VehicleCapacityConfig(
        manufacturer_capacity_liters=50.0,  # Bike storage capacity
        shared_ride_luggage_limit_kg=2.0
    ),
}


def get_vehicle_capacity(vehicle_type: VehicleType) -> Optional[VehicleCapacityConfig]:
    """Get vehicle capacity configuration."""
    return VEHICLE_CONFIG.get(vehicle_type)


def get_max_allowed_luggage(vehicle_type: VehicleType) -> float:
    """Get maximum allowed luggage in liters (60% rule)."""
    config = get_vehicle_capacity(vehicle_type)
    if not config:
        return 0.0
    return config.max_allowed_luggage_liters


def get_shared_ride_luggage_limit(vehicle_type: VehicleType) -> float:
    """Get shared ride luggage limit in kg."""
    config = get_vehicle_capacity(vehicle_type)
    if not config:
        return 0.0
    return config.shared_ride_luggage_limit_kg

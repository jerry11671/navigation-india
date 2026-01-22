"""
Admin Management Endpoints
Provides CRUD operations for drivers, riders, and vehicle types for admin panel
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid

router = APIRouter(prefix="/manage", tags=["admin-manage"])


# ============================================================================
# Models
# ============================================================================

class UserInfo(BaseModel):
    id: str
    email: Optional[str] = None
    phone_number: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_joined: Optional[str] = None


class DriverResponse(BaseModel):
    id: str
    driver_id: str
    user: Optional[UserInfo] = None
    vehicle_type_id: Optional[str] = None
    vehicle_category_name: Optional[str] = None
    vehicle_license_plate_number: Optional[str] = None
    vehicle_seating_capacity: Optional[int] = None
    vehicle_luggage_capacity: Optional[str] = None
    driving_license_number: Optional[str] = None
    subscription_type: Optional[str] = "FREE"
    is_active: bool = True
    created_at: Optional[str] = None


class RiderResponse(BaseModel):
    id: str
    rider_id: str
    user: Optional[UserInfo] = None
    is_active: bool = True
    created_at: Optional[str] = None


class VehicleTypeResponse(BaseModel):
    id: str
    name: str
    category: str
    base_fare: float
    rate_per_km: float
    rate_per_minute: float
    minimum_fare: float
    seating_capacity: int
    is_active: bool = True
    metadata: Optional[dict] = None


class RideResponse(BaseModel):
    id: str
    ride_id: str
    rider_id: Optional[str] = None
    driver_id: Optional[str] = None
    pickup_location: Optional[str] = None
    dropoff_location: Optional[str] = None
    status: str = "pending"
    fare: Optional[float] = None
    created_at: Optional[str] = None


# ============================================================================
# Mock Data (In production, these would come from database)
# ============================================================================

MOCK_VEHICLE_TYPES = [
    {
        "id": "vt-001",
        "name": "Mini",
        "category": "passenger",
        "base_fare": 30.0,
        "rate_per_km": 8.0,
        "rate_per_minute": 1.0,
        "minimum_fare": 50.0,
        "seating_capacity": 4,
        "is_active": True,
        "metadata": {"type": "car", "sub_type": "Hatchback"},
    },
    {
        "id": "vt-002",
        "name": "Sedan",
        "category": "passenger",
        "base_fare": 50.0,
        "rate_per_km": 12.0,
        "rate_per_minute": 1.5,
        "minimum_fare": 80.0,
        "seating_capacity": 4,
        "is_active": True,
        "metadata": {"type": "car", "sub_type": "Sedan"},
    },
    {
        "id": "vt-003",
        "name": "SUV",
        "category": "passenger",
        "base_fare": 80.0,
        "rate_per_km": 15.0,
        "rate_per_minute": 2.0,
        "minimum_fare": 120.0,
        "seating_capacity": 6,
        "is_active": True,
        "metadata": {"type": "car", "sub_type": "SUV"},
    },
    {
        "id": "vt-004",
        "name": "Auto",
        "category": "passenger",
        "base_fare": 20.0,
        "rate_per_km": 6.0,
        "rate_per_minute": 0.5,
        "minimum_fare": 30.0,
        "seating_capacity": 3,
        "is_active": True,
        "metadata": {"type": "passenger_auto", "sub_type": "Standard Auto"},
    },
]

# In-memory storage for demo (replace with DB in production)
_drivers_store: List[dict] = []
_riders_store: List[dict] = []
_rides_store: List[dict] = []


# ============================================================================
# Driver Endpoints
# ============================================================================

@router.get("/drivers/", response_model=List[DriverResponse])
async def list_drivers():
    """List all drivers"""
    return _drivers_store


@router.post("/drivers/", response_model=DriverResponse)
async def create_driver(
    user: str,
    vehicle_type_id: str,
    vehicle_category_name: str = "",
    vehicle_license_plate_number: str = "",
    vehicle_seating_capacity: int = 4,
    vehicle_luggage_capacity: str = "Medium",
    driving_license_number: str = "",
):
    """Create a new driver"""
    driver_id = f"DRV-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.utcnow().isoformat()
    
    driver = {
        "id": driver_id,
        "driver_id": driver_id,
        "user": {
            "id": user,
            "email": f"{user}@example.com",
            "phone_number": "+91" + "".join([str(i % 10) for i in range(10)]),
            "first_name": "Driver",
            "last_name": user[:4].upper(),
            "date_joined": now,
        },
        "vehicle_type_id": vehicle_type_id,
        "vehicle_category_name": vehicle_category_name,
        "vehicle_license_plate_number": vehicle_license_plate_number,
        "vehicle_seating_capacity": vehicle_seating_capacity,
        "vehicle_luggage_capacity": vehicle_luggage_capacity,
        "driving_license_number": driving_license_number,
        "subscription_type": "FREE",
        "is_active": True,
        "created_at": now,
    }
    
    _drivers_store.append(driver)
    return driver


@router.get("/drivers/{driver_id}", response_model=DriverResponse)
async def get_driver(driver_id: str):
    """Get a specific driver"""
    for driver in _drivers_store:
        if driver["id"] == driver_id or driver["driver_id"] == driver_id:
            return driver
    raise HTTPException(status_code=404, detail="Driver not found")


@router.delete("/drivers/{driver_id}")
async def delete_driver(driver_id: str):
    """Delete a driver"""
    global _drivers_store
    _drivers_store = [d for d in _drivers_store if d["id"] != driver_id and d["driver_id"] != driver_id]
    return {"success": True, "message": "Driver deleted"}


# ============================================================================
# Rider Endpoints
# ============================================================================

@router.get("/riders/", response_model=List[RiderResponse])
async def list_riders():
    """List all riders"""
    return _riders_store


@router.post("/riders/", response_model=RiderResponse)
async def create_rider(
    phone_number: str,
    first_name: str = "",
    last_name: str = "",
    email: str = "",
):
    """Create a new rider"""
    rider_id = f"RDR-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.utcnow().isoformat()
    
    rider = {
        "id": rider_id,
        "rider_id": rider_id,
        "user": {
            "id": rider_id,
            "email": email or f"{phone_number}@rider.navigate.com",
            "phone_number": phone_number,
            "first_name": first_name or "Rider",
            "last_name": last_name or rider_id[-4:],
            "date_joined": now,
        },
        "is_active": True,
        "created_at": now,
    }
    
    _riders_store.append(rider)
    return rider


@router.get("/riders/{rider_id}", response_model=RiderResponse)
async def get_rider(rider_id: str):
    """Get a specific rider"""
    for rider in _riders_store:
        if rider["id"] == rider_id or rider["rider_id"] == rider_id:
            return rider
    raise HTTPException(status_code=404, detail="Rider not found")


@router.delete("/riders/{rider_id}")
async def delete_rider(rider_id: str):
    """Delete a rider"""
    global _riders_store
    _riders_store = [r for r in _riders_store if r["id"] != rider_id and r["rider_id"] != rider_id]
    return {"success": True, "message": "Rider deleted"}


# ============================================================================
# Vehicle Type Endpoints
# ============================================================================

@router.get("/vehicle-types/", response_model=List[VehicleTypeResponse])
async def list_vehicle_types():
    """List all vehicle types"""
    return MOCK_VEHICLE_TYPES


@router.get("/vehicle-types/{vehicle_type_id}", response_model=VehicleTypeResponse)
async def get_vehicle_type(vehicle_type_id: str):
    """Get a specific vehicle type"""
    for vt in MOCK_VEHICLE_TYPES:
        if vt["id"] == vehicle_type_id:
            return vt
    raise HTTPException(status_code=404, detail="Vehicle type not found")


# ============================================================================
# Private Rides Endpoints (for Driver App)
# ============================================================================

@router.get("/private-rides/available")
async def get_available_private_rides():
    """Get available private rides for drivers"""
    # Return mock available rides for now
    return [
        {
            "id": "ride-001",
            "pickup_location": {"lat": 19.0760, "lng": 72.8777, "address": "Andheri Station, Mumbai"},
            "dropoff_location": {"lat": 19.1136, "lng": 72.8697, "address": "Goregaon Station, Mumbai"},
            "estimated_fare": 150.0,
            "distance_km": 5.2,
            "duration_mins": 18,
            "vehicle_type": "Mini",
            "status": "pending",
            "created_at": datetime.now().isoformat(),
        },
        {
            "id": "ride-002", 
            "pickup_location": {"lat": 19.0176, "lng": 72.8562, "address": "Bandra Kurla Complex, Mumbai"},
            "dropoff_location": {"lat": 19.0596, "lng": 72.8295, "address": "Juhu Beach, Mumbai"},
            "estimated_fare": 120.0,
            "distance_km": 4.1,
            "duration_mins": 15,
            "vehicle_type": "Sedan",
            "status": "pending",
            "created_at": datetime.now().isoformat(),
        },
    ]


# ============================================================================
# Rides Endpoints
# ============================================================================

@router.get("/rides/", response_model=List[RideResponse])
async def list_rides(status: Optional[str] = None):
    """List all rides, optionally filtered by status"""
    if status:
        return [r for r in _rides_store if r.get("status") == status]
    return _rides_store


@router.get("/rides/{ride_id}", response_model=RideResponse)
async def get_ride(ride_id: str):
    """Get a specific ride"""
    for ride in _rides_store:
        if ride["id"] == ride_id or ride["ride_id"] == ride_id:
            return ride
    raise HTTPException(status_code=404, detail="Ride not found")


# ============================================================================
# Stats Endpoints for Dashboard
# ============================================================================

@router.get("/stats/overview")
async def get_stats_overview():
    """Get overview statistics for admin dashboard"""
    return {
        "total_drivers": len(_drivers_store),
        "total_riders": len(_riders_store),
        "total_rides": len(_rides_store),
        "active_rides": len([r for r in _rides_store if r.get("status") == "active"]),
        "completed_rides": len([r for r in _rides_store if r.get("status") == "completed"]),
        "cancelled_rides": len([r for r in _rides_store if r.get("status") == "cancelled"]),
        "vehicle_types": len(MOCK_VEHICLE_TYPES),
    }

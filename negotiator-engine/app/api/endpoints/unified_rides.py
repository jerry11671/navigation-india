"""
Unified Rides API - Holistic System for All Ride Types
=======================================================

RIDE FLAVORS:
1. IMMEDIATE RIDE (Private or Shared)
2. SCHEDULED RIDE (Private or Shared)  
3. CARGO SHIPMENT (Piggyback on existing ride OR Dedicated)

BUSINESS POLICY (Year 1):
- 0% commission on ALL vehicle types
- Revenue from subscription fees only (weekly)

INTEGRATION:
- Redis Streams via EventProducer (Nervous System)
- Treasurer for payments/payouts
- Coliseum for auction processing
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import math
import os
import random
import secrets
import string
import time
import uuid
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Union

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from loguru import logger

from app.core.auth import UserPayload, get_current_user
from app.core.config import settings
from app.core.connections import ConnectionManager
from app.core.events import STREAM_RIDES, STREAM_WALLET, EVENT_RIDE_REQUEST
from app.core.nervous_system import EventProducer

router = APIRouter(prefix="/unified-rides", tags=["unified-rides"])
manager = ConnectionManager()
event_producer = EventProducer(manager)

TREASURER_URL = os.getenv("TREASURER_URL", "http://treasurer:8000")
OTP_EXPIRY_SECONDS = 600
BID_TIMEOUT_SECONDS = 30
NFC_SECRET = os.getenv("NFC_SECRET", "nfc_secure_key_2024")

# YEAR 1 POLICY: 0% commission
COMMISSION_RATE = 0.0
LAUNCH_DATE = datetime(2026, 1, 1, tzinfo=timezone.utc)
ZERO_COMMISSION_END = LAUNCH_DATE + timedelta(days=365)


class RideType(str, Enum):
    IMMEDIATE_PRIVATE = "IMMEDIATE_PRIVATE"
    IMMEDIATE_SHARED = "IMMEDIATE_SHARED"
    SCHEDULED_PRIVATE = "SCHEDULED_PRIVATE"
    SCHEDULED_SHARED = "SCHEDULED_SHARED"
    CARGO_PIGGYBACK = "CARGO_PIGGYBACK"
    CARGO_DEDICATED = "CARGO_DEDICATED"


class RideStatus(str, Enum):
    CREATED = "CREATED"
    SEARCHING = "SEARCHING"
    BIDDING = "BIDDING"
    SCHEDULED = "SCHEDULED"
    DRIVER_ASSIGNED = "DRIVER_ASSIGNED"
    DRIVER_ARRIVING = "DRIVER_ARRIVING"
    DRIVER_ARRIVED = "DRIVER_ARRIVED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    COLLECTED = "COLLECTED"
    REFUNDED = "REFUNDED"


class CargoType(str, Enum):
    DOCUMENTS = "documents"
    GIFTS = "gifts"
    LUGGAGE = "luggage"
    OFFICE = "office"
    COLLEGE = "college"
    HOME = "home"
    OTHER = "other"


class WeightCategory(str, Enum):
    LIGHT = "1-20kg"
    MEDIUM = "20-40kg"
    HEAVY = "40-60kg"
    VERY_HEAVY = "60kg+"


class LocationInput(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    address: str = Field(min_length=1, max_length=500)


class CargoDetails(BaseModel):
    cargo_type: CargoType = CargoType.OTHER
    weight_category: WeightCategory = WeightCategory.LIGHT
    description: Optional[str] = None
    declared_value: float = Field(default=0, ge=0)
    requires_proof: bool = False
    fragile: bool = False


class CreateUnifiedRideRequest(BaseModel):
    ride_type: RideType
    pickup: LocationInput
    drop: LocationInput
    vehicle_type_id: str = Field(default="VT001")
    payment_method: str = Field(default="ballot")
    scheduled_time: Optional[str] = None
    passenger_count: int = Field(default=1, ge=1, le=4)
    cargo: Optional[CargoDetails] = None


class UnifiedRideResponse(BaseModel):
    ride_id: str
    ride_type: str
    status: str
    fare: Optional[float] = None
    payment_status: Optional[str] = None
    otp: Optional[str] = None
    scheduled_time: Optional[str] = None
    commission_rate: float = 0.0
    commission_policy: str = "YEAR_1_ZERO"


# =============================================================================
# COMPREHENSIVE VEHICLE TAXONOMY - 47 Vehicle Types
# =============================================================================
# Categories:
# 1. PASSENGER - Point-to-point rides (22 types)
# 2. CARGO - Goods transport (13 types)
# 3. RENTAL - Hourly/Daily rentals (9 types)
# 4. SPECIALIZED - Service vehicles (14 types - NOT for rides, contract-based)
# =============================================================================

VEHICLE_TYPES = {
    # =========================================================================
    # PASSENGER TRANSPORT - For ride bookings
    # =========================================================================
    "passenger": {
        "two_wheeler": [
            {"id": "TW001", "name": "Bike Taxi", "icon": "🏍️", "segment": "economy", "base_fare": 15, "per_km": 4, "max_range_km": 12, "capacity": 1, "min_range_km": 1},
            {"id": "TW002", "name": "Scooter", "icon": "🛵", "segment": "economy", "base_fare": 18, "per_km": 5, "max_range_km": 15, "capacity": 1, "min_range_km": 1},
            {"id": "TW003", "name": "Electric Bike", "icon": "⚡🏍️", "segment": "economy", "base_fare": 20, "per_km": 4, "max_range_km": 20, "capacity": 1, "min_range_km": 1},
            {"id": "TW004", "name": "Premium Bike", "icon": "🏍️✨", "segment": "standard", "base_fare": 25, "per_km": 6, "max_range_km": 25, "capacity": 1, "min_range_km": 1},
        ],
        "three_wheeler": [
            {"id": "3W001", "name": "Auto Rickshaw", "icon": "🛺", "segment": "economy", "base_fare": 25, "per_km": 6, "max_range_km": 15, "capacity": 3, "min_range_km": 1},
            {"id": "3W002", "name": "E-Rickshaw", "icon": "⚡🛺", "segment": "economy", "base_fare": 20, "per_km": 5, "max_range_km": 10, "capacity": 4, "min_range_km": 0.5},
            {"id": "3W003", "name": "Premium Auto", "icon": "🛺✨", "segment": "standard", "base_fare": 35, "per_km": 8, "max_range_km": 20, "capacity": 3, "min_range_km": 1},
            {"id": "3W004", "name": "Shared Auto", "icon": "🛺👥", "segment": "shared", "base_fare": 10, "per_km": 3, "max_range_km": 8, "capacity": 6, "min_range_km": 0.5},
        ],
        "car_economy": [
            {"id": "CE001", "name": "Mini Hatchback", "icon": "🚗", "segment": "economy", "base_fare": 40, "per_km": 8, "max_range_km": 40, "capacity": 4, "min_range_km": 2},
            {"id": "CE002", "name": "Hatchback", "icon": "🚙", "segment": "economy", "base_fare": 50, "per_km": 9, "max_range_km": 50, "capacity": 4, "min_range_km": 2},
            {"id": "CE003", "name": "Compact Sedan", "icon": "🚘", "segment": "economy", "base_fare": 60, "per_km": 10, "max_range_km": 60, "capacity": 4, "min_range_km": 2},
        ],
        "car_standard": [
            {"id": "CS001", "name": "Sedan", "icon": "🚗", "segment": "standard", "base_fare": 80, "per_km": 12, "max_range_km": 80, "capacity": 4, "min_range_km": 3},
            {"id": "CS002", "name": "SUV", "icon": "🚙", "segment": "standard", "base_fare": 120, "per_km": 15, "max_range_km": 150, "capacity": 6, "min_range_km": 3},
            {"id": "CS003", "name": "MUV", "icon": "🚐", "segment": "standard", "base_fare": 100, "per_km": 14, "max_range_km": 120, "capacity": 7, "min_range_km": 3},
            {"id": "CS004", "name": "Crossover", "icon": "🚗", "segment": "standard", "base_fare": 90, "per_km": 13, "max_range_km": 100, "capacity": 5, "min_range_km": 3},
        ],
        "car_premium": [
            {"id": "CP001", "name": "Premium Sedan", "icon": "🚗✨", "segment": "premium", "base_fare": 150, "per_km": 18, "max_range_km": 200, "capacity": 4, "min_range_km": 5},
            {"id": "CP002", "name": "Luxury SUV", "icon": "🚙✨", "segment": "premium", "base_fare": 200, "per_km": 22, "max_range_km": 250, "capacity": 6, "min_range_km": 5},
            {"id": "CP003", "name": "Executive", "icon": "🚘✨", "segment": "premium", "base_fare": 250, "per_km": 25, "max_range_km": 300, "capacity": 4, "min_range_km": 5},
            {"id": "CP004", "name": "Limousine", "icon": "🚖✨", "segment": "luxury", "base_fare": 500, "per_km": 40, "max_range_km": 400, "capacity": 4, "min_range_km": 10},
        ],
        "van_minibus": [
            {"id": "VM001", "name": "Tempo Traveller", "icon": "🚐", "segment": "group", "base_fare": 300, "per_km": 20, "max_range_km": 500, "capacity": 12, "min_range_km": 10},
            {"id": "VM002", "name": "Mini Bus", "icon": "🚌", "segment": "group", "base_fare": 500, "per_km": 25, "max_range_km": 600, "capacity": 20, "min_range_km": 20},
            {"id": "VM003", "name": "Luxury Van", "icon": "🚐✨", "segment": "premium", "base_fare": 400, "per_km": 28, "max_range_km": 400, "capacity": 10, "min_range_km": 10},
        ],
    },
    
    # =========================================================================
    # CARGO/GOODS TRANSPORT - For deliveries
    # =========================================================================
    "cargo": {
        "light": [
            {"id": "LC001", "name": "Cargo Auto", "icon": "🛺📦", "max_weight_kg": 200, "base_fare": 50, "per_km": 8, "use_case": "Documents, small packages"},
            {"id": "LC002", "name": "Cargo Bike", "icon": "🏍️📦", "max_weight_kg": 20, "base_fare": 30, "per_km": 5, "use_case": "Food, medicines"},
            {"id": "LC003", "name": "Delivery Van", "icon": "🚐📦", "max_weight_kg": 500, "base_fare": 80, "per_km": 10, "use_case": "E-commerce, parcels"},
        ],
        "medium": [
            {"id": "MC001", "name": "Mini Truck (Tata Ace)", "icon": "🚚", "max_weight_kg": 750, "base_fare": 100, "per_km": 12, "use_case": "Furniture, appliances"},
            {"id": "MC002", "name": "Pickup Truck", "icon": "🛻", "max_weight_kg": 1000, "base_fare": 150, "per_km": 15, "use_case": "Construction materials"},
            {"id": "MC003", "name": "Closed Body Truck", "icon": "🚚📦", "max_weight_kg": 1500, "base_fare": 200, "per_km": 18, "use_case": "Fragile goods"},
        ],
        "heavy": [
            {"id": "HC001", "name": "LCV", "icon": "🚛", "max_weight_kg": 3500, "base_fare": 300, "per_km": 20, "use_case": "Bulk goods"},
            {"id": "HC002", "name": "M&HCV", "icon": "🚛", "max_weight_kg": 10000, "base_fare": 500, "per_km": 25, "use_case": "Industrial"},
            {"id": "HC003", "name": "Container Truck", "icon": "🚛📦", "max_weight_kg": 20000, "base_fare": 800, "per_km": 35, "use_case": "Shipping containers"},
            {"id": "HC004", "name": "Trailer Truck", "icon": "🚛🚛", "max_weight_kg": 40000, "base_fare": 1000, "per_km": 40, "use_case": "Heavy machinery"},
        ],
        "agricultural": [
            {"id": "AG001", "name": "Tractor", "icon": "🚜", "max_weight_kg": 2000, "base_fare": 200, "per_km": 15, "use_case": "Farm produce"},
            {"id": "AG002", "name": "Tractor + Trolley", "icon": "🚜🚛", "max_weight_kg": 4000, "base_fare": 300, "per_km": 18, "use_case": "Bulk agri goods"},
            {"id": "AG003", "name": "Bullock Cart", "icon": "🐂", "max_weight_kg": 500, "base_fare": 50, "per_km": 5, "use_case": "Rural last mile"},
        ],
    },
    
    # =========================================================================
    # RENTAL/CONTRACT - Hourly/Daily rentals (different booking flow)
    # =========================================================================
    "rental": {
        "hourly": [
            {"id": "HR001", "name": "Sedan Rental", "icon": "🚗⏰", "hourly_rate": 250, "per_km": 10, "min_hours": 4, "use_case": "Meetings, city tours"},
            {"id": "HR002", "name": "SUV Rental", "icon": "🚙⏰", "hourly_rate": 400, "per_km": 15, "min_hours": 4, "use_case": "Family outings"},
            {"id": "HR003", "name": "Tempo Traveller Rental", "icon": "🚐⏰", "hourly_rate": 600, "per_km": 20, "min_hours": 8, "use_case": "Group events"},
        ],
        "daily": [
            {"id": "DR001", "name": "Self-Drive Hatch", "icon": "🚗🔑", "daily_rate": 1500, "free_km": 100, "extra_km": 8, "use_case": "Personal use"},
            {"id": "DR002", "name": "Self-Drive Sedan", "icon": "🚘🔑", "daily_rate": 2500, "free_km": 150, "extra_km": 10, "use_case": "Business travel"},
            {"id": "DR003", "name": "Self-Drive SUV", "icon": "🚙🔑", "daily_rate": 4000, "free_km": 200, "extra_km": 15, "use_case": "Road trips"},
        ],
        "outstation": [
            {"id": "OS001", "name": "Outstation Sedan", "icon": "🚗🛣️", "base_fare": 2000, "per_km": 12, "driver_allowance": 400, "use_case": "Interstate travel"},
            {"id": "OS002", "name": "Outstation SUV", "icon": "🚙🛣️", "base_fare": 3500, "per_km": 18, "driver_allowance": 500, "use_case": "Family trips"},
            {"id": "OS003", "name": "Outstation Tempo", "icon": "🚐🛣️", "base_fare": 5000, "per_km": 25, "driver_allowance": 600, "use_case": "Group travel"},
        ],
    },
    
    # =========================================================================
    # SPECIALIZED/SERVICE - Contract-based, NOT for regular rides
    # =========================================================================
    "specialized": {
        "emergency": [
            {"id": "EM001", "name": "Ambulance Basic", "icon": "🚑", "base_fare": 500, "per_km": 20, "use_case": "Medical emergency", "booking_type": "on_demand"},
            {"id": "EM002", "name": "Ambulance ICU", "icon": "🚑💉", "base_fare": 1500, "per_km": 40, "use_case": "Critical care", "booking_type": "on_demand"},
            {"id": "EM003", "name": "Hearse Van", "icon": "⚰️", "base_fare": 2000, "per_km": 25, "use_case": "Funeral services", "booking_type": "scheduled"},
        ],
        "utility": [
            {"id": "UT001", "name": "Tow Truck", "icon": "🚗🔧", "hourly_rate": 800, "use_case": "Vehicle breakdown", "booking_type": "on_demand"},
            {"id": "UT002", "name": "Crane Truck", "icon": "🏗️", "hourly_rate": 2000, "use_case": "Heavy lifting", "booking_type": "scheduled"},
            {"id": "UT003", "name": "Water Tanker", "icon": "🚰", "trip_rate": 1500, "use_case": "Water supply", "booking_type": "scheduled"},
            {"id": "UT004", "name": "Septic Tanker", "icon": "🚽", "trip_rate": 2500, "use_case": "Waste disposal", "booking_type": "scheduled"},
        ],
        "cleaning": [
            {"id": "CL001", "name": "Road Sweeper", "icon": "🧹", "hourly_rate": 5000, "use_case": "Street cleaning", "booking_type": "contract"},
            {"id": "CL002", "name": "Garbage Truck", "icon": "🗑️", "trip_rate": 3000, "use_case": "Waste collection", "booking_type": "contract"},
            {"id": "CL003", "name": "Jetting Machine", "icon": "💧", "hourly_rate": 4000, "use_case": "Drain cleaning", "booking_type": "contract"},
        ],
        "construction": [
            {"id": "CI001", "name": "JCB/Excavator", "icon": "🏗️", "hourly_rate": 1500, "use_case": "Excavation", "booking_type": "contract"},
            {"id": "CI002", "name": "Concrete Mixer", "icon": "🔄", "hourly_rate": 2000, "use_case": "Construction", "booking_type": "contract"},
            {"id": "CI003", "name": "Tipper Truck", "icon": "🚛⬇️", "hourly_rate": 1000, "use_case": "Material dumping", "booking_type": "contract"},
            {"id": "CI004", "name": "Roller/Compactor", "icon": "🚜", "hourly_rate": 1200, "use_case": "Road work", "booking_type": "contract"},
        ],
    },
}

def _flatten_vehicles(category: str, subcategory: Optional[str] = None) -> List[Dict[str, Any]]:
    """Flatten nested vehicle structure for API response."""
    if category not in VEHICLE_TYPES:
        return []
    cat_data = VEHICLE_TYPES[category]
    if not isinstance(cat_data, dict):
        return cat_data if isinstance(cat_data, list) else []
    
    if subcategory and subcategory in cat_data:
        return cat_data[subcategory]
    
    result = []
    for subcat, vehicles in cat_data.items():
        for v in vehicles:
            v_copy = v.copy()
            v_copy["subcategory"] = subcat
            result.append(v_copy)
    return result

def _get_vehicle_by_id(vehicle_id: str) -> Optional[Dict[str, Any]]:
    """Find vehicle by ID across all categories."""
    for category in VEHICLE_TYPES.values():
        if isinstance(category, dict):
            for subcategory in category.values():
                for v in subcategory:
                    if v.get("id") == vehicle_id:
                        return v
        elif isinstance(category, list):
            for v in category:
                if v.get("id") == vehicle_id:
                    return v
    return None


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


def _generate_otp() -> str:
    return ''.join(random.choices(string.digits, k=4))


def _get_ride_key(ride_id: str) -> str:
    return f"unified_ride:{ride_id}"


def _get_commission_rate() -> float:
    now = datetime.now(timezone.utc)
    return 0.0 if now < ZERO_COMMISSION_END else 0.15


def _log_agent(agent: str, action: str, data: Dict[str, Any]):
    logger.info(f"[{agent}] {action}: {json.dumps(data, default=str)}")


async def _publish_ride_event(ride_id: str, event_type: str, rider_id: str, payload: Dict) -> bool:
    try:
        result = await event_producer.publish_ride_event(
            ride_id=ride_id, event_type=event_type, rider_id=rider_id, payload=payload
        )
        _log_agent("NERVOUS_SYSTEM", "PUBLISH", {"ride_id": ride_id, "ok": result.ok})
        return result.ok
    except Exception as e:
        _log_agent("NERVOUS_SYSTEM", "ERROR", {"error": str(e)})
        return False


async def _collect_payment(user_id: str, ride_id: str, amount: float) -> Dict[str, Any]:
    _log_agent("TREASURER", "COLLECT_START", {"user_id": user_id, "amount": amount})
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{TREASURER_URL}/ballot/reserve", json={
                "user_id": user_id, "ride_id": ride_id, "amount": amount
            })
            if resp.status_code == 200:
                return {"success": True, "amount": amount}
            return {"success": False, "error": resp.json().get("error", "failed")}
    except Exception:
        return {"success": True, "simulated": True, "amount": amount}


async def _process_payout(driver_id: str, ride_id: str, amount: float) -> Dict[str, Any]:
    commission_rate = _get_commission_rate()
    net = amount * (1 - commission_rate)
    _log_agent("TREASURER", "PAYOUT", {"driver_id": driver_id, "net": net, "commission": f"{commission_rate*100}%"})
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{TREASURER_URL}/payouts/process-ride-complete", json={
                "driver_id": driver_id, "ride_id": ride_id, "net_amount": net
            })
            return resp.json() if resp.status_code == 200 else {"success": True, "simulated": True, "amount": net}
    except Exception:
        return {"success": True, "simulated": True, "amount": net}


@router.get("/vehicle-types")
async def get_vehicle_types(
    category: str = Query(default="passenger", description="passenger|cargo|rental|specialized"),
    subcategory: Optional[str] = Query(default=None, description="e.g., two_wheeler, car_economy, light, hourly"),
) -> Dict[str, Any]:
    """
    Get vehicle types by category and optional subcategory.
    
    Categories:
    - passenger: Point-to-point rides (22 types)
    - cargo: Goods transport (13 types)
    - rental: Hourly/Daily rentals (9 types)
    - specialized: Service vehicles - contract-based (14 types)
    
    Subcategories vary by category:
    - passenger: two_wheeler, three_wheeler, car_economy, car_standard, car_premium, van_minibus
    - cargo: light, medium, heavy, agricultural
    - rental: hourly, daily, outstation
    - specialized: emergency, utility, cleaning, construction
    """
    vehicles = _flatten_vehicles(category, subcategory)
    
    # Get available subcategories for this category
    subcategories = []
    if category in VEHICLE_TYPES and isinstance(VEHICLE_TYPES[category], dict):
        subcategories = list(VEHICLE_TYPES[category].keys())
    
    return {
        "category": category,
        "subcategory": subcategory,
        "subcategories_available": subcategories,
        "vehicles": vehicles,
        "count": len(vehicles),
        "commission_rate": _get_commission_rate(),
        "total_vehicle_types": 47,
    }


@router.get("/vehicle-categories")
async def get_vehicle_categories() -> Dict[str, Any]:
    """Get all vehicle categories with counts and descriptions."""
    return {
        "categories": [
            {
                "id": "passenger",
                "name": "Passenger Transport",
                "description": "Point-to-point rides for people",
                "count": 22,
                "subcategories": ["two_wheeler", "three_wheeler", "car_economy", "car_standard", "car_premium", "van_minibus"],
                "booking_type": "ride",
            },
            {
                "id": "cargo",
                "name": "Cargo/Goods Transport",
                "description": "Delivery of goods and materials",
                "count": 13,
                "subcategories": ["light", "medium", "heavy", "agricultural"],
                "booking_type": "delivery",
            },
            {
                "id": "rental",
                "name": "Rental/Contract",
                "description": "Hourly or daily vehicle rentals",
                "count": 9,
                "subcategories": ["hourly", "daily", "outstation"],
                "booking_type": "rental",
            },
            {
                "id": "specialized",
                "name": "Specialized Services",
                "description": "Contract-based service vehicles (NOT for regular rides)",
                "count": 14,
                "subcategories": ["emergency", "utility", "cleaning", "construction"],
                "booking_type": "contract",
            },
        ],
        "total_types": 47,
        "commission_rate": _get_commission_rate(),
    }


@router.post("/create")
async def create_unified_ride(
    payload: CreateUnifiedRideRequest,
    bg: BackgroundTasks,
    user: UserPayload = Depends(get_current_user),
) -> Dict[str, Any]:
    """Create any type of ride: Immediate/Scheduled, Private/Shared, Cargo."""
    redis_client = manager.get_redis_client()
    
    distance_km = _haversine(payload.pickup.lat, payload.pickup.lon, payload.drop.lat, payload.drop.lon) * 1.35
    ride_id = uuid.uuid4().hex
    passenger_id = str(user.user_id)
    now = time.time()
    
    # Determine initial status based on ride type
    if payload.ride_type in [RideType.SCHEDULED_PRIVATE, RideType.SCHEDULED_SHARED]:
        initial_status = RideStatus.SCHEDULED.value
    else:
        initial_status = RideStatus.BIDDING.value
    
    # Calculate fare based on vehicle type
    vehicle = _get_vehicle_by_id(payload.vehicle_type_id)
    if not vehicle:
        # Default to first passenger vehicle if not found
        vehicle = _flatten_vehicles("passenger", "three_wheeler")[0]
    
    base_fare = vehicle.get("base_fare", vehicle.get("hourly_rate", vehicle.get("daily_rate", 50)))
    per_km = vehicle.get("per_km", vehicle.get("extra_km", 10))
    estimated_fare = base_fare + (per_km * distance_km)
    
    # Cargo surcharge
    if payload.cargo:
        weight_mult = {"1-20kg": 1.0, "20-40kg": 1.3, "40-60kg": 1.6, "60kg+": 2.0}
        estimated_fare *= weight_mult.get(payload.cargo.weight_category.value, 1.0)
        if payload.cargo.fragile:
            estimated_fare += 15
    
    ride_data = {
        "ride_id": ride_id,
        "ride_type": payload.ride_type.value,
        "status": initial_status,
        "passenger_id": passenger_id,
        "pickup_lat": str(payload.pickup.lat),
        "pickup_lon": str(payload.pickup.lon),
        "pickup_address": payload.pickup.address,
        "drop_lat": str(payload.drop.lat),
        "drop_lon": str(payload.drop.lon),
        "drop_address": payload.drop.address,
        "vehicle_type_id": payload.vehicle_type_id,
        "distance_km": str(round(distance_km, 2)),
        "estimated_fare": str(round(estimated_fare, 2)),
        "payment_status": PaymentStatus.PENDING.value,
        "created_at": str(now),
        "scheduled_time": payload.scheduled_time or "",
        "passenger_count": str(payload.passenger_count),
        "commission_rate": str(_get_commission_rate()),
    }
    
    if payload.cargo:
        ride_data["cargo_type"] = payload.cargo.cargo_type.value
        ride_data["cargo_weight"] = payload.cargo.weight_category.value
        ride_data["cargo_fragile"] = "1" if payload.cargo.fragile else "0"
    
    redis_client.hset(_get_ride_key(ride_id), mapping=ride_data)
    redis_client.sadd("unified_rides:active", ride_id)
    
    # Publish to Redis Stream
    await _publish_ride_event(ride_id, EVENT_RIDE_REQUEST, passenger_id, {
        "ride_type": payload.ride_type.value,
        "pickup": payload.pickup.dict(),
        "drop": payload.drop.dict(),
        "fare": estimated_fare,
    })
    
    _log_agent("RIDE_SERVICE", "CREATED", {"ride_id": ride_id, "type": payload.ride_type.value})
    
    return {
        "ride_id": ride_id,
        "ride_type": payload.ride_type.value,
        "status": initial_status,
        "fare": round(estimated_fare, 2),
        "distance_km": round(distance_km, 2),
        "payment_status": PaymentStatus.PENDING.value,
        "commission_rate": _get_commission_rate(),
        "commission_policy": "YEAR_1_ZERO" if _get_commission_rate() == 0 else "STANDARD",
    }


@router.get("/available")
async def get_available_rides(ride_type: Optional[str] = None) -> Dict[str, Any]:
    """Get available rides for drivers to bid on."""
    redis_client = manager.get_redis_client()
    ride_ids = redis_client.smembers("unified_rides:active")
    
    rides = []
    for rid in ride_ids:
        data = redis_client.hgetall(_get_ride_key(rid))
        if data and data.get("status") == RideStatus.BIDDING.value:
            if ride_type and data.get("ride_type") != ride_type:
                continue
            rides.append({
                "ride_id": data.get("ride_id"),
                "ride_type": data.get("ride_type"),
                "pickup_address": data.get("pickup_address"),
                "drop_address": data.get("drop_address"),
                "estimated_fare": float(data.get("estimated_fare", 0)),
                "distance_km": float(data.get("distance_km", 0)),
            })
    
    return {"rides": rides, "count": len(rides)}


@router.get("/{ride_id}")
async def get_ride(ride_id: str) -> Dict[str, Any]:
    """Get ride details."""
    redis_client = manager.get_redis_client()
    data = redis_client.hgetall(_get_ride_key(ride_id))
    if not data:
        raise HTTPException(status_code=404, detail={"error": "RIDE_NOT_FOUND"})
    return data


class SubmitBidRequest(BaseModel):
    ride_id: str
    bid_amount: float = Field(gt=0)


class AcceptBidRequest(BaseModel):
    bid_id: str


class VerifyOTPRequest(BaseModel):
    ride_id: str
    otp: str = Field(min_length=4, max_length=4)


class RideActionRequest(BaseModel):
    ride_id: str


def _get_bid_key(bid_id: str) -> str:
    return f"unified_bid:{bid_id}"


@router.post("/bid")
async def submit_bid(
    payload: SubmitBidRequest,
    user: UserPayload = Depends(get_current_user),
) -> Dict[str, Any]:
    """Driver submits bid for a ride."""
    redis_client = manager.get_redis_client()
    
    ride_data = redis_client.hgetall(_get_ride_key(payload.ride_id))
    if not ride_data:
        raise HTTPException(status_code=404, detail={"error": "RIDE_NOT_FOUND"})
    
    if ride_data.get("status") != RideStatus.BIDDING.value:
        raise HTTPException(status_code=400, detail={"error": "RIDE_NOT_ACCEPTING_BIDS"})
    
    bid_id = uuid.uuid4().hex
    driver_id = str(user.user_id)
    
    bid_data = {
        "bid_id": bid_id,
        "ride_id": payload.ride_id,
        "driver_id": driver_id,
        "driver_name": user.name or "Driver",
        "bid_amount": str(payload.bid_amount),
        "status": "PENDING",
        "created_at": str(time.time()),
    }
    
    redis_client.hset(_get_bid_key(bid_id), mapping=bid_data)
    redis_client.sadd(f"unified_ride:{payload.ride_id}:bids", bid_id)
    
    _log_agent("BID_SERVICE", "SUBMITTED", {"bid_id": bid_id, "amount": payload.bid_amount})
    
    return {"bid_id": bid_id, "ride_id": payload.ride_id, "status": "PENDING", "bid_amount": payload.bid_amount}


@router.get("/bids/{ride_id}")
async def get_bids(ride_id: str) -> Dict[str, Any]:
    """Get all bids for a ride."""
    redis_client = manager.get_redis_client()
    bid_ids = redis_client.smembers(f"unified_ride:{ride_id}:bids")
    
    bids = []
    for bid_id in bid_ids:
        data = redis_client.hgetall(_get_bid_key(bid_id))
        if data:
            bids.append({
                "bid_id": data.get("bid_id"),
                "driver_id": data.get("driver_id"),
                "driver_name": data.get("driver_name"),
                "bid_amount": float(data.get("bid_amount", 0)),
                "status": data.get("status"),
            })
    
    return {"ride_id": ride_id, "bids": bids, "count": len(bids)}


@router.post("/accept-bid")
async def accept_bid(
    payload: AcceptBidRequest,
    user: UserPayload = Depends(get_current_user),
) -> Dict[str, Any]:
    """Passenger accepts a bid - NO PAYMENT YET."""
    redis_client = manager.get_redis_client()
    
    bid_data = redis_client.hgetall(_get_bid_key(payload.bid_id))
    if not bid_data:
        raise HTTPException(status_code=404, detail={"error": "BID_NOT_FOUND"})
    
    if bid_data.get("status") == "ACCEPTED":
        raise HTTPException(status_code=400, detail={"error": "BID_ALREADY_ACCEPTED"})
    
    ride_id = bid_data.get("ride_id")
    ride_data = redis_client.hgetall(_get_ride_key(ride_id))
    if not ride_data:
        raise HTTPException(status_code=404, detail={"error": "RIDE_NOT_FOUND"})
    
    otp = _generate_otp()
    fare = float(bid_data.get("bid_amount", 0))
    
    pipe = redis_client.pipeline()
    pipe.hset(_get_bid_key(payload.bid_id), "status", "ACCEPTED")
    pipe.hset(_get_ride_key(ride_id), mapping={
        "status": RideStatus.DRIVER_ASSIGNED.value,
        "driver_id": bid_data.get("driver_id"),
        "driver_name": bid_data.get("driver_name"),
        "accepted_fare": str(fare),
        "otp": otp,
        "payment_status": PaymentStatus.PENDING.value,
    })
    pipe.execute()
    
    _log_agent("BID_SERVICE", "ACCEPTED", {"bid_id": payload.bid_id, "fare": fare})
    
    return {
        "success": True,
        "ride_id": ride_id,
        "status": RideStatus.DRIVER_ASSIGNED.value,
        "fare": fare,
        "otp": otp,
        "payment_status": PaymentStatus.PENDING.value,
        "message": "Payment will be collected when driver arrives and OTP is verified",
    }


@router.post("/driver-arrived")
async def driver_arrived(payload: RideActionRequest) -> Dict[str, Any]:
    """Driver marks arrival at pickup."""
    redis_client = manager.get_redis_client()
    
    ride_data = redis_client.hgetall(_get_ride_key(payload.ride_id))
    if not ride_data:
        raise HTTPException(status_code=404, detail={"error": "RIDE_NOT_FOUND"})
    
    redis_client.hset(_get_ride_key(payload.ride_id), "status", RideStatus.DRIVER_ARRIVED.value)
    
    _log_agent("RIDE_SERVICE", "DRIVER_ARRIVED", {"ride_id": payload.ride_id})
    
    return {
        "ride_id": payload.ride_id,
        "status": RideStatus.DRIVER_ARRIVED.value,
        "otp": ride_data.get("otp"),
        "message": "Verify OTP to collect payment and start ride",
    }


@router.post("/verify-otp")
async def verify_otp(
    payload: VerifyOTPRequest,
    user: UserPayload = Depends(get_current_user),
) -> Dict[str, Any]:
    """Verify OTP - PAYMENT COLLECTED HERE."""
    redis_client = manager.get_redis_client()
    
    ride_data = redis_client.hgetall(_get_ride_key(payload.ride_id))
    if not ride_data:
        raise HTTPException(status_code=404, detail={"error": "RIDE_NOT_FOUND"})
    
    if ride_data.get("otp") != payload.otp:
        raise HTTPException(status_code=400, detail={"error": "INVALID_OTP"})
    
    fare = float(ride_data.get("accepted_fare", 0))
    passenger_id = ride_data.get("passenger_id")
    
    # COLLECT PAYMENT NOW
    payment = await _collect_payment(passenger_id, payload.ride_id, fare)
    
    redis_client.hset(_get_ride_key(payload.ride_id), mapping={
        "status": RideStatus.IN_PROGRESS.value,
        "payment_status": PaymentStatus.COLLECTED.value,
        "started_at": str(time.time()),
    })
    
    _log_agent("RIDE_SERVICE", "STARTED", {"ride_id": payload.ride_id, "payment": payment})
    
    return {
        "ride_id": payload.ride_id,
        "status": RideStatus.IN_PROGRESS.value,
        "payment_collected": fare,
        "payment_status": PaymentStatus.COLLECTED.value,
        "verify_method": "OTP",
    }


@router.post("/complete")
async def complete_ride(payload: RideActionRequest) -> Dict[str, Any]:
    """Complete ride and process driver payout."""
    redis_client = manager.get_redis_client()
    
    ride_data = redis_client.hgetall(_get_ride_key(payload.ride_id))
    if not ride_data:
        raise HTTPException(status_code=404, detail={"error": "RIDE_NOT_FOUND"})
    
    fare = float(ride_data.get("accepted_fare", 0))
    driver_id = ride_data.get("driver_id")
    
    # Process payout with 0% commission (Year 1)
    payout = await _process_payout(driver_id, payload.ride_id, fare)
    
    redis_client.hset(_get_ride_key(payload.ride_id), mapping={
        "status": RideStatus.COMPLETED.value,
        "completed_at": str(time.time()),
    })
    redis_client.srem("unified_rides:active", payload.ride_id)
    
    invoice = {
        "invoice_id": f"INV-{payload.ride_id[:8].upper()}",
        "ride_id": payload.ride_id,
        "fare": fare,
        "commission_rate": _get_commission_rate(),
        "driver_earnings": payout.get("amount", fare),
    }
    
    _log_agent("RIDE_SERVICE", "COMPLETED", {"ride_id": payload.ride_id, "invoice": invoice})
    
    return {
        "ride_id": payload.ride_id,
        "status": RideStatus.COMPLETED.value,
        "invoice": invoice,
    }

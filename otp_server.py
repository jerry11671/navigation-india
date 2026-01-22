"""
Navigate Platform - Unified API Server
Handles: Authentication, Rides, Bidding, Invoices, Driver Operations
Enterprise-grade with Redis integration
"""

import random
import time
import uuid
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import redis

app = FastAPI(title="Navigate Platform API", version="2.0.0")

# CORS - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis connection
try:
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    redis_client.ping()
    print("✅ Redis connected")
except:
    redis_client = None
    print("⚠️ Redis not available - using in-memory storage")

# In-memory storage fallback
otp_store = {}
users_store = {}
drivers_store = {}
rides_store = {}
bids_store = {}
invoices_store = {}

# ============== MODELS ==============

class OTPRequest(BaseModel):
    phone_number: str

class OTPVerify(BaseModel):
    phone_number: str
    otp: str

class UserRegister(BaseModel):
    phone_number: str
    first_name: str
    last_name: str
    email: str
    dob: str = ""
    gender: str = ""
    user_type: str = "CUSTOMER"

class DriverRegister(BaseModel):
    phone_number: str
    first_name: str
    last_name: str
    email: str
    vehicle_number: str
    vehicle_type: str

class BookRideRequest(BaseModel):
    vehicle_category_requested: str
    vehicle_type_requested_id: str
    pickup_city: str
    pickup_address: Dict[str, Any]
    dropoff_address: Dict[str, Any]
    is_on_demand: bool = True
    passenger_ride_type: str = "shared"
    preferences: Dict[str, str] = {}
    estimated_distance_km: float = 0
    estimated_duration_minutes: int = 0
    payment_method: str = "Cash"
    stop_address: List[Dict] = []
    stop_coords: List[List[float]] = []

class BidRequest(BaseModel):
    ride_id: str
    driver_id: str
    amount: float
    eta_minutes: int = 5

class AcceptBidRequest(BaseModel):
    bid_id: str

class RideActionRequest(BaseModel):
    action: str
    reason: str = ""

class DriverLocationUpdate(BaseModel):
    latitude: float
    longitude: float

class CounterOfferRequest(BaseModel):
    bid_id: str
    counter_price: float

class DriverCounterActionRequest(BaseModel):
    bid_id: str
    action: str  # "accept" or "reject"
    bid_amount: float = 0

class DriverBidSubmitRequest(BaseModel):
    ride_id: str
    bid_amount: float

# ============== REDIS AUCTION KEYS ==============

AUCTION_TTL = 600  # 10 minutes
BID_TTL = 3600  # 1 hour

def get_auction_key(ride_id: str) -> str:
    return f"auction:{ride_id}"

def get_bids_key(ride_id: str) -> str:
    return f"auction:{ride_id}:bids"

def get_bid_key(bid_id: str) -> str:
    return f"bid:{bid_id}"

def get_counter_offer_key(bid_id: str) -> str:
    return f"counter:{bid_id}"

# ============== HELPER FUNCTIONS ==============

def generate_otp():
    return str(random.randint(100000, 999999))

def store_otp(key: str, otp: str, ttl: int = 300):
    if redis_client:
        redis_client.setex(f"otp:{key}", ttl, otp)
    else:
        otp_store[key] = {"otp": otp, "expires": time.time() + ttl}

def verify_otp_storage(key: str, otp: str) -> bool:
    if redis_client:
        stored = redis_client.get(f"otp:{key}")
        if stored == otp:
            redis_client.delete(f"otp:{key}")
            return True
        return False
    else:
        stored = otp_store.get(key)
        if stored and stored["otp"] == otp and time.time() < stored["expires"]:
            del otp_store[key]
            return True
        return False

def store_ride(ride_id: str, ride_data: dict):
    if redis_client:
        redis_client.setex(f"ride:{ride_id}", 86400, json.dumps(ride_data))
    rides_store[ride_id] = ride_data

def get_ride(ride_id: str) -> Optional[dict]:
    if redis_client:
        data = redis_client.get(f"ride:{ride_id}")
        if data:
            return json.loads(data)
    return rides_store.get(ride_id)

def update_ride(ride_id: str, updates: dict):
    ride = get_ride(ride_id)
    if ride:
        ride.update(updates)
        store_ride(ride_id, ride)
    return ride

def store_bid(bid_id: str, bid_data: dict):
    """Store bid with Redis sorted set for ranking by amount"""
    ride_id = bid_data['ride_id']
    if redis_client:
        # Store bid data
        redis_client.setex(get_bid_key(bid_id), BID_TTL, json.dumps(bid_data))
        # Add to sorted set (score = bid amount for ranking)
        redis_client.zadd(get_bids_key(ride_id), {bid_id: bid_data['amount']})
        # Set expiry on bids set
        redis_client.expire(get_bids_key(ride_id), BID_TTL)
    bids_store[bid_id] = bid_data

def get_bid(bid_id: str) -> Optional[dict]:
    """Get single bid by ID"""
    if redis_client:
        data = redis_client.get(get_bid_key(bid_id))
        if data:
            return json.loads(data)
    return bids_store.get(bid_id)

def update_bid(bid_id: str, updates: dict):
    """Update bid data"""
    bid = get_bid(bid_id)
    if bid:
        bid.update(updates)
        if redis_client:
            redis_client.setex(get_bid_key(bid_id), BID_TTL, json.dumps(bid))
        bids_store[bid_id] = bid
    return bid

def get_bids_for_ride(ride_id: str) -> List[dict]:
    """Get all bids for a ride, sorted by amount (highest first)"""
    bids = []
    if redis_client:
        # Get bid IDs sorted by amount (descending)
        bid_ids = redis_client.zrevrange(get_bids_key(ride_id), 0, -1)
        for bid_id in bid_ids:
            # Handle byte strings from Redis
            if isinstance(bid_id, bytes):
                bid_id = bid_id.decode('utf-8')
            data = redis_client.get(get_bid_key(bid_id))
            if data:
                bids.append(json.loads(data))
    
    # Fallback to in-memory store
    if not bids:
        for bid_id, bid in bids_store.items():
            if bid.get("ride_id") == ride_id:
                bids.append(bid)
        bids.sort(key=lambda x: x.get('amount', 0), reverse=True)
    return bids

def store_counter_offer(bid_id: str, counter_data: dict):
    """Store counter offer from rider"""
    if redis_client:
        redis_client.setex(get_counter_offer_key(bid_id), BID_TTL, json.dumps(counter_data))
    # Also update bid status
    update_bid(bid_id, {"status": "counter", "rider_counter_fare": counter_data['counter_price']})

def get_counter_offer(bid_id: str) -> Optional[dict]:
    """Get counter offer for a bid"""
    if redis_client:
        data = redis_client.get(get_counter_offer_key(bid_id))
        if data:
            return json.loads(data)
    bid = get_bid(bid_id)
    if bid and bid.get('rider_counter_fare'):
        return {"bid_id": bid_id, "counter_price": bid['rider_counter_fare']}
    return None

# ============== CUSTOMER AUTH ENDPOINTS ==============

@app.post("/api/v1/identity/login/otp/request")
async def customer_request_otp(payload: OTPRequest):
    phone = payload.phone_number
    otp = generate_otp()
    store_otp(f"customer:{phone}", otp)
    print(f"📱 Customer OTP for {phone}: {otp}")
    return {"success": True, "message": "OTP sent successfully", "otp": otp, "phone_number": phone}

@app.post("/api/v1/identity/login/otp/verify")
async def customer_verify_otp(payload: OTPVerify):
    if not verify_otp_storage(f"customer:{payload.phone_number}", payload.otp):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    token = f"customer_token_{payload.phone_number}_{int(time.time())}"
    print(f"✅ Customer OTP verified for {payload.phone_number}")
    return {"success": True, "token": token, "phone_number": payload.phone_number}

@app.get("/api/v1/identity/user/check")
async def check_customer_registration(phone_number: str):
    is_registered = phone_number in users_store
    return {"registered": is_registered, "phone_number": phone_number}

@app.post("/api/v1/identity/register")
async def register_customer(payload: UserRegister):
    users_store[payload.phone_number] = payload.dict()
    token = f"customer_token_{payload.phone_number}_{int(time.time())}"
    print(f"📝 Registered customer: {payload.first_name} {payload.last_name}")
    return {"success": True, "token": token, "user": payload.dict()}

# ============== DRIVER AUTH ENDPOINTS ==============

@app.post("/api/v1/identity/driver/login/otp/request")
async def driver_request_otp(payload: OTPRequest):
    phone = payload.phone_number
    otp = generate_otp()
    store_otp(f"driver:{phone}", otp)
    print(f"🚗 Driver OTP for {phone}: {otp}")
    return {"success": True, "message": "OTP sent successfully", "otp": otp, "phone_number": phone}

@app.post("/api/v1/identity/driver/login/otp/verify")
async def driver_verify_otp(payload: OTPVerify):
    if not verify_otp_storage(f"driver:{payload.phone_number}", payload.otp):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    token = f"driver_token_{payload.phone_number}_{int(time.time())}"
    print(f"✅ Driver OTP verified for {payload.phone_number}")
    return {"success": True, "token": token, "phone_number": payload.phone_number}

@app.get("/api/v1/identity/driver/check")
async def check_driver_registration(phone_number: str):
    is_registered = phone_number in drivers_store
    return {"registered": is_registered, "phone_number": phone_number}

@app.post("/api/v1/identity/driver/register")
async def register_driver(payload: DriverRegister):
    driver_id = f"DRV_{uuid.uuid4().hex[:8].upper()}"
    driver_data = {**payload.dict(), "driver_id": driver_id, "subscription": "FREE", "rating": 4.5, "trips": 0}
    drivers_store[payload.phone_number] = driver_data
    token = f"driver_token_{payload.phone_number}_{int(time.time())}"
    print(f"📝 Registered driver: {payload.first_name} - {payload.vehicle_number}")
    return {"success": True, "token": token, "driver": driver_data}

# ============== RIDE BOOKING ENDPOINTS (CUSTOMER) ==============

@app.get("/api/v1/riders/vehicle-types/")
async def get_vehicle_types(category: str = "passenger", segment: str = None):
    """Get all 45 vehicle types available on Navigate platform."""
    vehicles = [
        # ==================== PASSENGER VEHICLES (25 types) ====================
        # Economy Segment
        {"id": "VT001", "name": "Auto Rickshaw", "category": "passenger", "segment": "economy", "base_fare": 25, "per_km": 6, "per_min": 1, "seats": 3, "icon": "auto_rickshaw", "description": "Three-wheeler for short city rides"},
        {"id": "VT002", "name": "E-Rickshaw", "category": "passenger", "segment": "economy", "base_fare": 20, "per_km": 5, "per_min": 0.8, "seats": 4, "icon": "e_rickshaw", "description": "Electric rickshaw for eco-friendly travel"},
        {"id": "VT003", "name": "Bike Taxi", "category": "passenger", "segment": "economy", "base_fare": 15, "per_km": 4, "per_min": 0.5, "seats": 1, "icon": "bike_taxi", "description": "Two-wheeler for quick solo rides"},
        {"id": "VT004", "name": "Mini Hatchback", "category": "passenger", "segment": "economy", "base_fare": 40, "per_km": 8, "per_min": 1.2, "seats": 4, "icon": "mini", "description": "Compact car like Alto, Kwid"},
        {"id": "VT005", "name": "Hatchback", "category": "passenger", "segment": "economy", "base_fare": 50, "per_km": 9, "per_min": 1.5, "seats": 4, "icon": "hatchback", "description": "Standard hatchback like Swift, i20"},
        # Standard Segment
        {"id": "VT006", "name": "Sedan", "category": "passenger", "segment": "standard", "base_fare": 80, "per_km": 12, "per_min": 2, "seats": 4, "icon": "sedan", "description": "Comfortable sedan like Dzire, Amaze"},
        {"id": "VT007", "name": "Compact SUV", "category": "passenger", "segment": "standard", "base_fare": 90, "per_km": 13, "per_min": 2.2, "seats": 5, "icon": "compact_suv", "description": "Compact SUV like Brezza, Venue"},
        {"id": "VT008", "name": "MUV", "category": "passenger", "segment": "standard", "base_fare": 100, "per_km": 14, "per_min": 2.5, "seats": 7, "icon": "muv", "description": "Multi-utility vehicle like Ertiga, Marazzo"},
        {"id": "VT009", "name": "SUV", "category": "passenger", "segment": "standard", "base_fare": 120, "per_km": 15, "per_min": 2.8, "seats": 5, "icon": "suv", "description": "Standard SUV like Creta, Seltos"},
        {"id": "VT010", "name": "Electric Car", "category": "passenger", "segment": "standard", "base_fare": 70, "per_km": 10, "per_min": 1.8, "seats": 4, "icon": "electric_car", "description": "Electric vehicle like Nexon EV, ZS EV"},
        # Premium Segment
        {"id": "VT011", "name": "Premium Sedan", "category": "passenger", "segment": "premium", "base_fare": 150, "per_km": 18, "per_min": 3, "seats": 4, "icon": "premium_sedan", "description": "Premium sedan like Civic, Elantra"},
        {"id": "VT012", "name": "Premium SUV", "category": "passenger", "segment": "premium", "base_fare": 180, "per_km": 22, "per_min": 3.5, "seats": 5, "icon": "premium_suv", "description": "Premium SUV like Fortuner, Endeavour"},
        {"id": "VT013", "name": "Luxury Sedan", "category": "passenger", "segment": "premium", "base_fare": 250, "per_km": 30, "per_min": 5, "seats": 4, "icon": "luxury_sedan", "description": "Luxury sedan like BMW 3, Mercedes C-Class"},
        {"id": "VT014", "name": "Luxury SUV", "category": "passenger", "segment": "premium", "base_fare": 300, "per_km": 35, "per_min": 6, "seats": 5, "icon": "luxury_suv", "description": "Luxury SUV like BMW X5, Mercedes GLE"},
        {"id": "VT015", "name": "Executive", "category": "passenger", "segment": "premium", "base_fare": 400, "per_km": 45, "per_min": 8, "seats": 4, "icon": "executive", "description": "Executive class like BMW 7, Mercedes S-Class"},
        # Specialty Passenger
        {"id": "VT016", "name": "Wheelchair Accessible", "category": "passenger", "segment": "specialty", "base_fare": 100, "per_km": 14, "per_min": 2.5, "seats": 4, "icon": "wheelchair_accessible", "description": "Vehicle with wheelchair ramp/lift"},
        {"id": "VT017", "name": "Women Only", "category": "passenger", "segment": "specialty", "base_fare": 60, "per_km": 10, "per_min": 1.8, "seats": 4, "icon": "women_only", "description": "Female driver for female passengers"},
        {"id": "VT018", "name": "Pet Friendly", "category": "passenger", "segment": "specialty", "base_fare": 70, "per_km": 11, "per_min": 2, "seats": 4, "icon": "pet_friendly", "description": "Vehicle allowing pets"},
        {"id": "VT019", "name": "XL (6-Seater)", "category": "passenger", "segment": "specialty", "base_fare": 130, "per_km": 16, "per_min": 3, "seats": 6, "icon": "xl_6", "description": "6-seater for groups like Innova"},
        {"id": "VT020", "name": "XL (7-Seater)", "category": "passenger", "segment": "specialty", "base_fare": 150, "per_km": 18, "per_min": 3.2, "seats": 7, "icon": "xl_7", "description": "7-seater for large groups"},
        # Outstation & Long Distance
        {"id": "VT021", "name": "Outstation Sedan", "category": "passenger", "segment": "outstation", "base_fare": 1500, "per_km": 12, "per_min": 0, "seats": 4, "icon": "outstation_sedan", "description": "Sedan for intercity travel"},
        {"id": "VT022", "name": "Outstation SUV", "category": "passenger", "segment": "outstation", "base_fare": 2000, "per_km": 16, "per_min": 0, "seats": 6, "icon": "outstation_suv", "description": "SUV for intercity travel"},
        {"id": "VT023", "name": "Tempo Traveller (12)", "category": "passenger", "segment": "outstation", "base_fare": 3000, "per_km": 22, "per_min": 0, "seats": 12, "icon": "tempo_12", "description": "12-seater for group travel"},
        {"id": "VT024", "name": "Tempo Traveller (17)", "category": "passenger", "segment": "outstation", "base_fare": 4000, "per_km": 28, "per_min": 0, "seats": 17, "icon": "tempo_17", "description": "17-seater for large groups"},
        {"id": "VT025", "name": "Mini Bus (25)", "category": "passenger", "segment": "outstation", "base_fare": 5000, "per_km": 35, "per_min": 0, "seats": 25, "icon": "mini_bus", "description": "25-seater mini bus"},
        # ==================== LOGISTICS VEHICLES (20 types) ====================
        # Two-Wheeler Delivery
        {"id": "VT026", "name": "Bike Courier", "category": "logistics", "segment": "two_wheeler", "base_fare": 30, "per_km": 5, "per_min": 0.5, "max_weight_kg": 10, "icon": "bike_courier", "description": "Motorcycle for small parcels"},
        {"id": "VT027", "name": "Scooter Delivery", "category": "logistics", "segment": "two_wheeler", "base_fare": 25, "per_km": 4, "per_min": 0.5, "max_weight_kg": 8, "icon": "scooter_delivery", "description": "Scooter for light deliveries"},
        {"id": "VT028", "name": "E-Bike Delivery", "category": "logistics", "segment": "two_wheeler", "base_fare": 20, "per_km": 3, "per_min": 0.4, "max_weight_kg": 15, "icon": "e_bike_delivery", "description": "Electric bike for eco deliveries"},
        # Three-Wheeler Cargo
        {"id": "VT029", "name": "Auto Cargo", "category": "logistics", "segment": "three_wheeler", "base_fare": 50, "per_km": 8, "per_min": 1, "max_weight_kg": 300, "icon": "auto_cargo", "description": "Cargo auto for medium loads"},
        {"id": "VT030", "name": "E-Cart", "category": "logistics", "segment": "three_wheeler", "base_fare": 40, "per_km": 6, "per_min": 0.8, "max_weight_kg": 200, "icon": "e_cart", "description": "Electric cargo cart"},
        {"id": "VT031", "name": "Tata Ace", "category": "logistics", "segment": "three_wheeler", "base_fare": 80, "per_km": 10, "per_min": 1.2, "max_weight_kg": 500, "icon": "tata_ace", "description": "Mini truck for local delivery"},
        # Light Commercial Vehicles
        {"id": "VT032", "name": "Pickup (1 Ton)", "category": "logistics", "segment": "lcv", "base_fare": 150, "per_km": 14, "per_min": 2, "max_weight_kg": 1000, "icon": "pickup_1ton", "description": "1-ton pickup truck"},
        {"id": "VT033", "name": "Pickup (1.5 Ton)", "category": "logistics", "segment": "lcv", "base_fare": 200, "per_km": 16, "per_min": 2.5, "max_weight_kg": 1500, "icon": "pickup_1.5ton", "description": "1.5-ton pickup truck"},
        {"id": "VT034", "name": "Closed Body Van", "category": "logistics", "segment": "lcv", "base_fare": 180, "per_km": 15, "per_min": 2.2, "max_weight_kg": 1200, "icon": "closed_van", "description": "Enclosed van for secure cargo"},
        {"id": "VT035", "name": "Refrigerated Van", "category": "logistics", "segment": "lcv", "base_fare": 250, "per_km": 20, "per_min": 3, "max_weight_kg": 1000, "icon": "reefer_van", "description": "Temperature-controlled van"},
        # Medium Commercial Vehicles
        {"id": "VT036", "name": "Eicher (3 Ton)", "category": "logistics", "segment": "mcv", "base_fare": 400, "per_km": 22, "per_min": 3.5, "max_weight_kg": 3000, "icon": "eicher_3ton", "description": "3-ton truck for bulk cargo"},
        {"id": "VT037", "name": "Truck (5 Ton)", "category": "logistics", "segment": "mcv", "base_fare": 600, "per_km": 28, "per_min": 4, "max_weight_kg": 5000, "icon": "truck_5ton", "description": "5-ton truck for heavy loads"},
        {"id": "VT038", "name": "Container (7 Ton)", "category": "logistics", "segment": "mcv", "base_fare": 800, "per_km": 32, "per_min": 5, "max_weight_kg": 7000, "icon": "container_7ton", "description": "7-ton container truck"},
        # Heavy Commercial Vehicles
        {"id": "VT039", "name": "Truck (10 Ton)", "category": "logistics", "segment": "hcv", "base_fare": 1200, "per_km": 38, "per_min": 6, "max_weight_kg": 10000, "icon": "truck_10ton", "description": "10-ton truck for industrial cargo"},
        {"id": "VT040", "name": "Truck (15 Ton)", "category": "logistics", "segment": "hcv", "base_fare": 1800, "per_km": 45, "per_min": 7, "max_weight_kg": 15000, "icon": "truck_15ton", "description": "15-ton truck for heavy industrial"},
        {"id": "VT041", "name": "Trailer (20 Ton)", "category": "logistics", "segment": "hcv", "base_fare": 2500, "per_km": 55, "per_min": 8, "max_weight_kg": 20000, "icon": "trailer_20ton", "description": "20-ton trailer for bulk transport"},
        {"id": "VT042", "name": "Container Trailer (40ft)", "category": "logistics", "segment": "hcv", "base_fare": 3500, "per_km": 65, "per_min": 10, "max_weight_kg": 25000, "icon": "container_40ft", "description": "40ft container for port logistics"},
        # Specialty Logistics
        {"id": "VT043", "name": "Flatbed Truck", "category": "logistics", "segment": "specialty", "base_fare": 1500, "per_km": 40, "per_min": 6, "max_weight_kg": 12000, "icon": "flatbed", "description": "Open flatbed for machinery/equipment"},
        {"id": "VT044", "name": "Tanker", "category": "logistics", "segment": "specialty", "base_fare": 2000, "per_km": 50, "per_min": 8, "max_weight_kg": 15000, "icon": "tanker", "description": "Liquid tanker for fuel/chemicals"},
        {"id": "VT045", "name": "Car Carrier", "category": "logistics", "segment": "specialty", "base_fare": 3000, "per_km": 60, "per_min": 10, "max_weight_kg": 18000, "icon": "car_carrier", "description": "Multi-car transport trailer"},
    ]
    result = [v for v in vehicles if v["category"] == category]
    if segment:
        result = [v for v in result if v.get("segment") == segment]
    return result

@app.get("/api/v1/vehicle-segments/")
async def get_vehicle_segments(category: str = None):
    """Get vehicle segments for UI grouping."""
    segments = {
        "passenger": [
            {"id": "economy", "name": "Economy", "description": "Affordable rides for daily commute"},
            {"id": "standard", "name": "Standard", "description": "Comfortable rides for all occasions"},
            {"id": "premium", "name": "Premium", "description": "Luxury experience for special occasions"},
            {"id": "specialty", "name": "Specialty", "description": "Special needs and group travel"},
            {"id": "outstation", "name": "Outstation", "description": "Intercity and long-distance travel"},
        ],
        "logistics": [
            {"id": "two_wheeler", "name": "Two-Wheeler", "description": "Quick delivery for small parcels"},
            {"id": "three_wheeler", "name": "Three-Wheeler", "description": "Local delivery for medium loads"},
            {"id": "lcv", "name": "Light Commercial", "description": "1-2 ton capacity trucks"},
            {"id": "mcv", "name": "Medium Commercial", "description": "3-7 ton capacity trucks"},
            {"id": "hcv", "name": "Heavy Commercial", "description": "10+ ton capacity trucks"},
            {"id": "specialty", "name": "Specialty", "description": "Specialized transport vehicles"},
        ],
    }
    if category:
        return {category: segments.get(category, [])}
    return segments

@app.post("/api/v1/riders/book-ride/")
async def book_ride(payload: BookRideRequest):
    ride_id = f"RIDE_{uuid.uuid4().hex[:12].upper()}"
    
    # Calculate estimated fare
    base_fare = 80
    per_km = 12
    estimated_fare = base_fare + (payload.estimated_distance_km * per_km)
    
    ride_data = {
        "id": ride_id,
        "status": "searching",
        "vehicle_category": payload.vehicle_category_requested,
        "vehicle_type_id": payload.vehicle_type_requested_id,
        "pickup_city": payload.pickup_city,
        "pickup_address": payload.pickup_address,
        "dropoff_address": payload.dropoff_address,
        "is_on_demand": payload.is_on_demand,
        "ride_type": payload.passenger_ride_type,
        "preferences": payload.preferences,
        "estimated_distance_km": payload.estimated_distance_km,
        "estimated_duration_minutes": payload.estimated_duration_minutes,
        "estimated_fare": round(estimated_fare, 2),
        "payment_method": payload.payment_method,
        "payment_status": "pending",
        "stop_address": payload.stop_address,
        "stop_coords": payload.stop_coords,
        "created_at": datetime.utcnow().isoformat(),
        "driver": None,
        "bids": [],
    }
    
    store_ride(ride_id, ride_data)
    
    # Publish to Redis for drivers
    if redis_client:
        redis_client.publish("new_rides", json.dumps({"ride_id": ride_id, "city": payload.pickup_city}))
    
    print(f"🚗 New ride created: {ride_id}")
    return {"status": 201, "message": {"id": ride_id}, "ride": ride_data}

@app.get("/api/v1/riders/{ride_id}/")
async def get_ride_details(ride_id: str):
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    return ride

@app.get("/api/v1/riders/{ride_id}/bids/")
async def get_ride_bids(ride_id: str):
    bids = get_bids_for_ride(ride_id)
    return {"data": bids, "count": len(bids)}

@app.post("/api/v1/riders/bids/accept/")
async def accept_bid(payload: AcceptBidRequest):
    bid = bids_store.get(payload.bid_id)
    if not bid:
        raise HTTPException(status_code=404, detail="Bid not found")
    
    ride = get_ride(bid["ride_id"])
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    # Update ride with driver info
    ride["status"] = "driver_assigned"
    ride["driver"] = bid["driver"]
    ride["accepted_bid"] = bid
    ride["accepted_at"] = datetime.utcnow().isoformat()
    store_ride(bid["ride_id"], ride)
    
    print(f"✅ Bid accepted: {payload.bid_id} for ride {bid['ride_id']}")
    return {"success": True, "ride": ride}

@app.post("/api/v1/riders/bids/counter-offer/")
async def rider_counter_offer(payload: CounterOfferRequest):
    """Rider sends counter offer to driver's bid"""
    bid = get_bid(payload.bid_id)
    if not bid:
        raise HTTPException(status_code=404, detail="Bid not found")
    
    ride = get_ride(bid['ride_id'])
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    # Get fare values
    rider_initial_fare = ride.get('estimated_fare', 100)
    driver_bid_amount = bid.get('amount', 0)
    
    # Counter price validation:
    # - If driver bid > initial fare: counter should be between initial and driver bid
    # - If driver bid < initial fare: counter should be between driver bid and initial fare
    min_price = min(rider_initial_fare, driver_bid_amount)
    max_price = max(rider_initial_fare, driver_bid_amount)
    
    if payload.counter_price < min_price * 0.8:  # Allow 20% below minimum
        raise HTTPException(status_code=400, detail=f"Counter price too low. Minimum: ₹{min_price * 0.8:.0f}")
    if payload.counter_price > max_price * 1.2:  # Allow 20% above maximum
        raise HTTPException(status_code=400, detail=f"Counter price too high. Maximum: ₹{max_price * 1.2:.0f}")
    
    counter_data = {
        "bid_id": payload.bid_id,
        "ride_id": bid['ride_id'],
        "driver_id": bid['driver_id'],
        "rider_initial_fare": rider_initial_fare,
        "driver_bid_amount": driver_bid_amount,
        "counter_price": payload.counter_price,
        "status": "pending",
        "created_at": datetime.utcnow().isoformat()
    }
    
    store_counter_offer(payload.bid_id, counter_data)
    
    # Update ride status to indicate counter offer in progress
    update_ride(bid['ride_id'], {"status": "counter"})
    
    print(f"💰 Rider counter offer: ₹{payload.counter_price} for bid {payload.bid_id} (Driver bid: ₹{driver_bid_amount})")
    return {"success": True, "counter_offer": counter_data}

@app.patch("/api/v1/riders/{ride_id}")
async def update_ride_status(ride_id: str, payload: RideActionRequest):
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    if payload.action == "cancel_by_rider":
        ride["status"] = "cancelled_by_rider"
        ride["cancel_reason"] = payload.reason
        ride["cancelled_at"] = datetime.utcnow().isoformat()
    
    store_ride(ride_id, ride)
    print(f"🔄 Ride {ride_id} updated: {payload.action}")
    return {"success": True, "ride": ride}

@app.get("/api/v1/riders/")
async def get_rider_rides():
    return list(rides_store.values())

# ============== DRIVER ENDPOINTS ==============

@app.get("/api/v1/rides/available/")
async def get_available_rides(city: str = None):
    available = []
    for ride_id, ride in rides_store.items():
        if ride.get("status") == "searching":
            if city is None or ride.get("pickup_city", "").lower() == city.lower():
                available.append(ride)
    return available

@app.post("/api/v1/drivers/location/")
async def update_driver_location(payload: DriverLocationUpdate, driver_id: str = "test_driver"):
    if redis_client:
        redis_client.geoadd("driver_locations", (payload.longitude, payload.latitude, driver_id))
        redis_client.setex(f"driver_location:{driver_id}", 300, json.dumps({
            "lat": payload.latitude, "lng": payload.longitude, "updated_at": datetime.utcnow().isoformat()
        }))
    print(f"📍 Driver {driver_id} location: {payload.latitude}, {payload.longitude}")
    return {"success": True}

@app.post("/api/v1/drivers/ride/{ride_id}/bid")
async def submit_bid(ride_id: str, payload: BidRequest):
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    bid_id = f"BID_{uuid.uuid4().hex[:8].upper()}"
    driver = drivers_store.get(payload.driver_id, {
        "driver_id": payload.driver_id,
        "name": "Test Driver",
        "phone": "+919876543210",
        "vehicle_number": "KA-01-AB-1234",
        "vehicle_type": "Sedan",
        "vehicle_color": "White",
        "rating": 4.5,
        "trips": 150
    })
    
    bid_data = {
        "bid_id": bid_id,
        "ride_id": ride_id,
        "driver_id": payload.driver_id,
        "driver": driver,
        "amount": payload.amount,
        "eta_minutes": payload.eta_minutes,
        "status": "pending",
        "created_at": datetime.utcnow().isoformat()
    }
    
    store_bid(bid_id, bid_data)
    print(f"💰 New bid: {bid_id} - ₹{payload.amount} for ride {ride_id}")
    return {"success": True, "bid": bid_data}

@app.post("/api/v1/drivers/ride/{ride_id}/accept")
async def driver_accept_ride(ride_id: str, driver_id: str = "test_driver"):
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    driver = drivers_store.get(driver_id, {
        "driver_id": driver_id,
        "name": "Test Driver",
        "phone": "+919876543210",
        "vehicle_number": "KA-01-AB-1234",
        "vehicle_type": "Sedan",
        "vehicle_color": "White",
        "rating": 4.5,
        "trips": 150
    })
    
    ride["status"] = "driver_assigned"
    ride["driver"] = driver
    ride["accepted_at"] = datetime.utcnow().isoformat()
    store_ride(ride_id, ride)
    
    print(f"✅ Driver {driver_id} accepted ride {ride_id}")
    return {"success": True, "ride": ride}

@app.post("/api/v1/drivers/ride/{ride_id}/arrived")
async def driver_arrived(ride_id: str):
    ride = update_ride(ride_id, {"status": "arrived", "arrived_at": datetime.utcnow().isoformat()})
    print(f"📍 Driver arrived for ride {ride_id}")
    return {"success": True, "ride": ride}

@app.post("/api/v1/drivers/ride/{ride_id}/start")
async def start_ride(ride_id: str):
    ride = update_ride(ride_id, {"status": "in_progress", "started_at": datetime.utcnow().isoformat()})
    print(f"🚗 Ride started: {ride_id}")
    return {"success": True, "ride": ride}

@app.post("/api/v1/drivers/ride/{ride_id}/complete")
async def complete_ride(ride_id: str, final_fare: float = None):
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    # Calculate final fare
    if final_fare is None:
        final_fare = ride.get("estimated_fare", 100)
    
    # Generate invoice
    invoice_id = f"INV_{uuid.uuid4().hex[:10].upper()}"
    invoice = {
        "invoice_id": invoice_id,
        "ride_id": ride_id,
        "base_fare": 80,
        "distance_fare": round(ride.get("estimated_distance_km", 10) * 12, 2),
        "time_fare": round(ride.get("estimated_duration_minutes", 20) * 1.5, 2),
        "subtotal": round(final_fare * 0.85, 2),
        "gst": round(final_fare * 0.18, 2),
        "platform_fee": round(final_fare * 0.05, 2),
        "total": round(final_fare, 2),
        "payment_method": ride.get("payment_method", "Cash"),
        "payment_status": "completed" if ride.get("payment_method") == "Cash" else "pending",
        "created_at": datetime.utcnow().isoformat(),
        "driver": ride.get("driver"),
        "pickup": ride.get("pickup_address"),
        "dropoff": ride.get("dropoff_address"),
    }
    
    invoices_store[invoice_id] = invoice
    
    ride["status"] = "completed"
    ride["completed_at"] = datetime.utcnow().isoformat()
    ride["final_fare"] = final_fare
    ride["invoice_id"] = invoice_id
    store_ride(ride_id, ride)
    
    print(f"✅ Ride completed: {ride_id}, Invoice: {invoice_id}, Fare: ₹{final_fare}")
    return {"success": True, "ride": ride, "invoice": invoice}

@app.get("/api/v1/drivers/rides/")
async def get_driver_rides(driver_id: str = None):
    driver_rides = []
    for ride in rides_store.values():
        if driver_id is None or (ride.get("driver") and ride["driver"].get("driver_id") == driver_id):
            driver_rides.append(ride)
    return driver_rides

@app.get("/api/v1/drivers/ride-details/{ride_id}/")
async def get_driver_ride_details(ride_id: str):
    """Get ride details for driver view"""
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    return [ride]  # Return as list to match temporary folder API

@app.post("/api/v1/drivers/{ride_id}/bids/submit/")
async def driver_submit_bid(ride_id: str, payload: DriverBidSubmitRequest):
    """Driver submits a bid for a ride - matches temporary folder API"""
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    if ride.get("status") not in ["searching", "requested", "counter"]:
        raise HTTPException(status_code=400, detail="Ride is not accepting bids")
    
    # Generate driver ID (in real app, get from auth token)
    driver_id = f"DRV_{uuid.uuid4().hex[:6].upper()}"
    
    driver = {
        "driver_id": driver_id,
        "name": f"Driver {driver_id[-4:]}",
        "phone": f"+91{random.randint(7000000000, 9999999999)}",
        "vehicle_number": f"KA-{random.randint(1,99):02d}-{chr(random.randint(65,90))}{chr(random.randint(65,90))}-{random.randint(1000,9999)}",
        "vehicle_type": ride.get("vehicle_category", "Sedan"),
        "vehicle_color": random.choice(["White", "Black", "Silver", "Blue"]),
        "rating": round(random.uniform(4.0, 5.0), 1),
        "trips": random.randint(50, 500)
    }
    
    bid_id = f"BID_{uuid.uuid4().hex[:8].upper()}"
    bid_data = {
        "bid_id": bid_id,
        "bidId": bid_id,  # Alias for frontend compatibility
        "ride_id": ride_id,
        "driver_id": driver_id,
        "driverId": driver_id,
        "driver": driver,
        "amount": payload.bid_amount,
        "bid_amount": payload.bid_amount,
        "eta_minutes": random.randint(3, 10),
        "status": "pending",
        "created_at": datetime.utcnow().isoformat(),
        "driver_current_location": {
            "latitude": 12.9716 + random.uniform(-0.05, 0.05),
            "longitude": 77.5946 + random.uniform(-0.05, 0.05)
        },
        "driver_gender": random.choice(["male", "female"])
    }
    
    store_bid(bid_id, bid_data)
    drivers_store[driver_id] = driver
    
    print(f"💰 Driver bid submitted: {bid_id} - ₹{payload.bid_amount} for ride {ride_id}")
    return {
        "status": 201,
        "message": "Bid placed successfully",
        "data": {"bidId": bid_id, "bid_id": bid_id}
    }

@app.get("/api/v1/drivers/counter-offer/{bid_id}/")
async def get_driver_counter_offer(bid_id: str):
    """Driver polls for counter offer from rider"""
    counter = get_counter_offer(bid_id)
    if not counter:
        return []  # No counter offer yet
    
    bid = get_bid(bid_id)
    ride = get_ride(bid['ride_id']) if bid else None
    
    # Build response matching temporary folder model
    response = {
        "riderId": ride.get("rider_id", "RIDER_001") if ride else "",
        "driverId": bid.get("driver_id", "") if bid else "",
        "rideId": bid.get("ride_id", "") if bid else "",
        "totalDistance": ride.get("estimated_distance_km", 10) if ride else 10,
        "driverAndRiderDistance": 2.5,
        "noOfPassengers": 1,
        "typeOfTheLoad": "",
        "weightOfTheLoad": 0,
        "fare": {
            "riderInitialFare": ride.get("estimated_fare", 100) if ride else 100,
            "driverBidAmt": bid.get("amount", 0) if bid else 0,
            "riderCounterFare": counter.get("counter_price", 0)
        },
        "bidAction": "counter",
        "pickup": ride.get("pickup_address", {}) if ride else {},
        "dropOffLocations": [ride.get("dropoff_address", {})] if ride else [],
        "rideStatus": "counter",
        "paymentReceived": False,
        "paymentTransactionId": ""
    }
    
    return [response]

@app.post("/api/v1/drivers/bids/acceptedOrrejected/counter-action/")
async def driver_counter_action(payload: DriverCounterActionRequest):
    """Driver accepts or rejects rider's counter offer"""
    bid = get_bid(payload.bid_id)
    if not bid:
        raise HTTPException(status_code=404, detail="Bid not found")
    
    ride = get_ride(bid['ride_id'])
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    if payload.action == "accept":
        # Driver accepts counter offer - ride is confirmed
        final_fare = bid.get('rider_counter_fare', bid.get('amount', 0))
        
        ride["status"] = "driver_assigned"
        ride["driver"] = bid["driver"]
        ride["accepted_bid"] = bid
        ride["final_fare"] = final_fare
        ride["accepted_at"] = datetime.utcnow().isoformat()
        store_ride(bid['ride_id'], ride)
        
        update_bid(payload.bid_id, {"status": "accepted", "final_amount": final_fare})
        
        print(f"✅ Driver accepted counter offer: ₹{final_fare} for ride {bid['ride_id']}")
        return {"success": True, "message": "Counter offer accepted", "ride": ride}
    
    elif payload.action == "reject":
        # Driver rejects counter offer
        update_bid(payload.bid_id, {"status": "counter_rejected"})
        
        # Reset ride status to searching
        update_ride(bid['ride_id'], {"status": "searching"})
        
        print(f"❌ Driver rejected counter offer for ride {bid['ride_id']}")
        return {"success": True, "message": "Counter offer rejected"}
    
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use 'accept' or 'reject'")

@app.get("/api/v1/drivers/dashboard/")
async def get_driver_dashboard(driver_id: str = "test_driver"):
    completed_rides = [r for r in rides_store.values() if r.get("status") == "completed" and r.get("driver", {}).get("driver_id") == driver_id]
    total_earnings = sum(r.get("final_fare", 0) for r in completed_rides)
    
    return {
        "driver_id": driver_id,
        "total_rides": len(completed_rides),
        "total_earnings": round(total_earnings, 2),
        "today_rides": len([r for r in completed_rides if r.get("completed_at", "").startswith(datetime.utcnow().strftime("%Y-%m-%d"))]),
        "rating": 4.5,
        "online_status": True
    }

# ============== INVOICE ENDPOINTS ==============

@app.get("/api/v1/invoices/{invoice_id}")
async def get_invoice(invoice_id: str):
    invoice = invoices_store.get(invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice

@app.get("/api/v1/riders/invoices/")
async def get_rider_invoices():
    return list(invoices_store.values())

# ============== SIMULATION ENDPOINTS ==============

@app.post("/api/v1/simulate/driver-bid/{ride_id}")
async def simulate_driver_bid(ride_id: str):
    """Simulate a driver placing a bid on a ride"""
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    # Create simulated driver
    driver_id = f"DRV_{uuid.uuid4().hex[:6].upper()}"
    driver_names = ["Rajesh Kumar", "Amit Singh", "Suresh Patel", "Vikram Sharma", "Deepak Verma"]
    
    driver = {
        "driver_id": driver_id,
        "name": random.choice(driver_names),
        "phone": f"+91{random.randint(7000000000, 9999999999)}",
        "vehicle_number": f"KA-{random.randint(1,99):02d}-{chr(random.randint(65,90))}{chr(random.randint(65,90))}-{random.randint(1000,9999)}",
        "vehicle_type": ride.get("vehicle_category", "Sedan"),
        "vehicle_color": random.choice(["White", "Black", "Silver", "Blue", "Red"]),
        "rating": round(random.uniform(4.0, 5.0), 1),
        "trips": random.randint(50, 500)
    }
    
    # Calculate bid amount
    base_fare = ride.get("estimated_fare", 100)
    bid_amount = round(base_fare * random.uniform(0.9, 1.1), 2)
    
    bid_id = f"BID_{uuid.uuid4().hex[:8].upper()}"
    bid_data = {
        "bid_id": bid_id,
        "ride_id": ride_id,
        "driver_id": driver_id,
        "driver": driver,
        "amount": bid_amount,
        "eta_minutes": random.randint(3, 10),
        "status": "pending",
        "created_at": datetime.utcnow().isoformat()
    }
    
    store_bid(bid_id, bid_data)
    drivers_store[driver_id] = driver
    
    print(f"🤖 Simulated bid: {driver['name']} - ₹{bid_amount} for ride {ride_id}")
    return {"success": True, "bid": bid_data}

@app.post("/api/v1/simulate/complete-ride/{ride_id}")
async def simulate_complete_ride(ride_id: str):
    """Simulate the complete ride flow: driver assigned -> arrived -> started -> completed"""
    ride = get_ride(ride_id)
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    
    # Assign driver if not assigned
    if not ride.get("driver"):
        driver_id = f"DRV_{uuid.uuid4().hex[:6].upper()}"
        ride["driver"] = {
            "driver_id": driver_id,
            "name": "Simulated Driver",
            "phone": "+919876543210",
            "vehicle_number": "KA-01-SIM-1234",
            "vehicle_type": "Sedan",
            "vehicle_color": "White",
            "rating": 4.5,
            "trips": 100
        }
    
    ride["status"] = "completed"
    ride["completed_at"] = datetime.utcnow().isoformat()
    ride["final_fare"] = ride.get("estimated_fare", 150)
    
    # Generate invoice
    invoice_id = f"INV_{uuid.uuid4().hex[:10].upper()}"
    final_fare = ride["final_fare"]
    invoice = {
        "invoice_id": invoice_id,
        "ride_id": ride_id,
        "base_fare": 80,
        "distance_fare": round(ride.get("estimated_distance_km", 10) * 12, 2),
        "time_fare": round(ride.get("estimated_duration_minutes", 20) * 1.5, 2),
        "subtotal": round(final_fare * 0.85, 2),
        "gst": round(final_fare * 0.18, 2),
        "platform_fee": round(final_fare * 0.05, 2),
        "total": round(final_fare, 2),
        "payment_method": ride.get("payment_method", "Cash"),
        "payment_status": "completed",
        "created_at": datetime.utcnow().isoformat(),
        "driver": ride.get("driver"),
        "pickup": ride.get("pickup_address"),
        "dropoff": ride.get("dropoff_address"),
    }
    
    invoices_store[invoice_id] = invoice
    ride["invoice_id"] = invoice_id
    store_ride(ride_id, ride)
    
    print(f"🎉 Simulated ride completion: {ride_id}, Invoice: {invoice_id}")
    return {"success": True, "ride": ride, "invoice": invoice}

# ============== HEALTH CHECK ==============

@app.get("/health")
async def health():
    redis_status = "connected" if redis_client else "not_available"
    return {
        "status": "healthy",
        "service": "navigate-platform-api",
        "redis": redis_status,
        "rides_count": len(rides_store),
        "drivers_count": len(drivers_store),
        "users_count": len(users_store)
    }

@app.get("/")
async def root():
    return {"service": "Navigate Platform API", "version": "2.0.0", "status": "ONLINE"}

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Navigate Platform API on port 8030...")
    uvicorn.run(app, host="0.0.0.0", port=8030)

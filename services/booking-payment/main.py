"""
Navigate Booking & Payment Service
Consolidated: Ride Lifecycle + Payments + Wallet
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import httpx
import os
import redis
import secrets
from datetime import datetime
from decimal import Decimal

app = FastAPI(title="Navigate Booking & Payment Service", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/2")
CORE_API_URL = os.getenv("CORE_API_URL", "http://core-api:8000")
LOCATION_SERVICE_URL = os.getenv("LOCATION_SERVICE_URL", "http://location-service:8003")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification:8004")
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
BASE_FARE = float(os.getenv("BASE_FARE", 50))
PER_KM_RATE = float(os.getenv("PER_KM_RATE", 12))
PER_MIN_RATE = float(os.getenv("PER_MIN_RATE", 2))

redis_client = redis.from_url(REDIS_URL, decode_responses=True)

# ============================================================================
# MODELS
# ============================================================================

class CreateBookingRequest(BaseModel):
    customer_id: str
    pickup_lat: float
    pickup_lng: float
    pickup_address: str
    dropoff_lat: float
    dropoff_lng: float
    dropoff_address: str
    vehicle_type: str = "sedan"
    payment_method: str = "wallet"

class StartRideRequest(BaseModel):
    ride_id: str
    driver_id: str
    otp: str

class CompleteRideRequest(BaseModel):
    ride_id: str
    driver_id: str

class ProcessPaymentRequest(BaseModel):
    ride_id: str
    amount: float
    customer_id: str
    payment_method: str = "razorpay"

class AddMoneyRequest(BaseModel):
    user_id: str
    amount: float
    payment_gateway_id: str

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def calculate_fare(distance_km: float, duration_min: float) -> dict:
    """Calculate ride fare"""
    base = BASE_FARE
    distance_charge = distance_km * PER_KM_RATE
    time_charge = duration_min * PER_MIN_RATE
    
    subtotal = base + distance_charge + time_charge
    gst = subtotal * 0.05  # 5% GST
    total = subtotal + gst
    
    return {
        "base_fare": round(base, 2),
        "distance_charge": round(distance_charge, 2),
        "time_charge": round(time_charge, 2),
        "subtotal": round(subtotal, 2),
        "gst": round(gst, 2),
        "total": round(total, 2),
        "breakdown": {
            "distance_km": round(distance_km, 2),
            "duration_min": round(duration_min, 2)
        }
    }

async def notify_customer(customer_id: str, message: str, data: dict = None):
    """Send notification to customer"""
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            await client.post(
                f"{NOTIFICATION_SERVICE_URL}/notification/send-push",
                json={
                    "user_id": customer_id,
                    "title": "Navigate",
                    "message": message,
                    "data": data or {}
                }
            )
        except:
            pass

async def notify_driver(driver_id: str, message: str, data: dict = None):
    """Send notification to driver"""
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            await client.post(
                f"{NOTIFICATION_SERVICE_URL}/notification/send-push",
                json={
                    "user_id": driver_id,
                    "title": "Navigate",
                    "message": message,
                    "data": data or {}
                }
            )
        except:
            pass

# ============================================================================
# MODULE 1: BOOKING
# ============================================================================

@app.post("/booking/create")
async def create_booking(request: CreateBookingRequest):
    """Create new ride booking"""
    # Calculate distance using location service
    async with httpx.AsyncClient(timeout=10.0) as client:
        eta_response = await client.get(
            f"{LOCATION_SERVICE_URL}/location/eta",
            params={
                "from_lat": request.pickup_lat,
                "from_lng": request.pickup_lng,
                "to_lat": request.dropoff_lat,
                "to_lng": request.dropoff_lng
            }
        )
        
        if eta_response.status_code != 200:
            raise HTTPException(status_code=503, detail="Location service unavailable")
        
        eta_data = eta_response.json()
        distance_km = eta_data["distance_km"]
        duration_min = eta_data["eta_minutes"]
    
    # Calculate fare
    fare = calculate_fare(distance_km, duration_min)
    
    # Generate ride ID and OTP
    ride_id = secrets.token_hex(8)
    ride_otp = str(secrets.randbelow(9000) + 1000)  # 4-digit OTP
    
    # Store booking in Redis
    booking_data = {
        "ride_id": ride_id,
        "customer_id": request.customer_id,
        "pickup": {"lat": request.pickup_lat, "lng": request.pickup_lng, "address": request.pickup_address},
        "dropoff": {"lat": request.dropoff_lat, "lng": request.dropoff_lng, "address": request.dropoff_address},
        "vehicle_type": request.vehicle_type,
        "payment_method": request.payment_method,
        "fare": fare,
        "otp": ride_otp,
        "status": "pending",
        "created_at": datetime.utcnow().isoformat()
    }
    
    redis_client.setex(f"booking:{ride_id}", 3600, str(booking_data))
    
    # Find drivers via core API matching service
    async with httpx.AsyncClient(timeout=10.0) as client:
        match_response = await client.post(
            f"{CORE_API_URL}/matching/find-driver",
            json={
                "customer_id": request.customer_id,
                "pickup_lat": request.pickup_lat,
                "pickup_lng": request.pickup_lng,
                "dropoff_lat": request.dropoff_lat,
                "dropoff_lng": request.dropoff_lng,
                "vehicle_type": request.vehicle_type
            }
        )
        
        if match_response.status_code != 200:
            raise HTTPException(status_code=503, detail="Matching service unavailable")
        
        match_data = match_response.json()
    
    return {
        "success": True,
        "ride_id": ride_id,
        "fare_estimate": fare,
        "nearby_drivers": match_data.get("drivers", []),
        "otp": ride_otp,
        "status": "pending"
    }

@app.post("/booking/start")
async def start_ride(request: StartRideRequest):
    """Start ride with OTP verification"""
    booking_data = redis_client.get(f"booking:{request.ride_id}")
    
    if not booking_data:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    booking = eval(booking_data)
    
    # Verify OTP
    if booking["otp"] != request.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    
    # Update status
    booking["status"] = "in_progress"
    booking["driver_id"] = request.driver_id
    booking["started_at"] = datetime.utcnow().isoformat()
    
    redis_client.setex(f"booking:{request.ride_id}", 3600, str(booking))
    redis_client.setex(f"active_ride:driver:{request.driver_id}", 3600, request.ride_id)
    redis_client.setex(f"active_ride:customer:{booking['customer_id']}", 3600, request.ride_id)
    
    # Notify customer
    await notify_customer(
        booking["customer_id"],
        "Your ride has started!",
        {"ride_id": request.ride_id}
    )
    
    return {
        "success": True,
        "ride_id": request.ride_id,
        "status": "in_progress",
        "started_at": booking["started_at"]
    }

@app.post("/booking/complete")
async def complete_ride(request: CompleteRideRequest):
    """Complete ride and process payment"""
    booking_data = redis_client.get(f"booking:{request.ride_id}")
    
    if not booking_data:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    booking = eval(booking_data)
    
    if booking["status"] != "in_progress":
        raise HTTPException(status_code=400, detail="Ride not in progress")
    
    # Update status
    booking["status"] = "completed"
    booking["completed_at"] = datetime.utcnow().isoformat()
    
    # Calculate actual duration
    started_at = datetime.fromisoformat(booking["started_at"])
    completed_at = datetime.utcnow()
    actual_duration_min = (completed_at - started_at).total_seconds() / 60
    
    # Recalculate fare with actual duration
    final_fare = calculate_fare(
        booking["fare"]["breakdown"]["distance_km"],
        actual_duration_min
    )
    
    booking["final_fare"] = final_fare
    
    redis_client.setex(f"booking:{request.ride_id}", 86400, str(booking))  # Keep for 24h
    
    # Process payment
    payment_result = await process_ride_payment(
        request.ride_id,
        final_fare["total"],
        booking["customer_id"],
        booking.get("driver_id")
    )
    
    # Clear active rides
    redis_client.delete(f"active_ride:driver:{request.driver_id}")
    redis_client.delete(f"active_ride:customer:{booking['customer_id']}")
    
    # Notify both parties
    await notify_customer(
        booking["customer_id"],
        f"Ride completed! Total: ₹{final_fare['total']}",
        {"ride_id": request.ride_id, "fare": final_fare}
    )
    
    await notify_driver(
        booking.get("driver_id"),
        f"Ride completed! Earned: ₹{final_fare['total'] * 0.8}",
        {"ride_id": request.ride_id}
    )
    
    return {
        "success": True,
        "ride_id": request.ride_id,
        "final_fare": final_fare,
        "payment_status": payment_result["status"],
        "completed_at": booking["completed_at"]
    }

@app.get("/booking/{ride_id}")
async def get_booking(ride_id: str):
    """Get booking details"""
    booking_data = redis_client.get(f"booking:{ride_id}")
    
    if not booking_data:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    return eval(booking_data)

# ============================================================================
# MODULE 2: PAYMENT
# ============================================================================

async def process_ride_payment(ride_id: str, amount: float, customer_id: str, driver_id: str = None) -> dict:
    """Process payment for completed ride"""
    # Deduct from customer wallet
    customer_balance = float(redis_client.get(f"wallet:{customer_id}") or "0")
    
    if customer_balance < amount:
        return {"status": "failed", "reason": "insufficient_balance"}
    
    # Deduct from customer
    new_customer_balance = customer_balance - amount
    redis_client.set(f"wallet:{customer_id}", str(new_customer_balance))
    
    # Add to driver wallet (80% of fare, 20% platform fee)
    if driver_id:
        driver_earnings = amount * 0.8
        driver_balance = float(redis_client.get(f"wallet:{driver_id}") or "0")
        new_driver_balance = driver_balance + driver_earnings
        redis_client.set(f"wallet:{driver_id}", str(new_driver_balance))
    
    # Store transaction
    txn_id = secrets.token_hex(16)
    txn_data = {
        "txn_id": txn_id,
        "ride_id": ride_id,
        "customer_id": customer_id,
        "driver_id": driver_id,
        "amount": amount,
        "platform_fee": amount * 0.2,
        "driver_earnings": amount * 0.8 if driver_id else 0,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    redis_client.setex(f"transaction:{txn_id}", 86400 * 30, str(txn_data))  # Keep for 30 days
    
    return {"status": "success", "transaction_id": txn_id}

@app.post("/payment/process")
async def process_payment(request: ProcessPaymentRequest):
    """Process payment (called internally or by admin)"""
    result = await process_ride_payment(
        request.ride_id,
        request.amount,
        request.customer_id
    )
    return result

# ============================================================================
# MODULE 3: WALLET
# ============================================================================

@app.post("/wallet/add-money")
async def add_money(request: AddMoneyRequest):
    """Add money to wallet via payment gateway"""
    # TODO: Integrate with actual payment gateway (Razorpay/Stripe)
    # For now, mock implementation
    
    current_balance = float(redis_client.get(f"wallet:{request.user_id}") or "0")
    new_balance = current_balance + request.amount
    
    redis_client.set(f"wallet:{request.user_id}", str(new_balance))
    
    # Store transaction
    txn_id = secrets.token_hex(16)
    txn_data = {
        "txn_id": txn_id,
        "user_id": request.user_id,
        "type": "credit",
        "amount": request.amount,
        "payment_gateway": "razorpay",
        "payment_gateway_id": request.payment_gateway_id,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    redis_client.setex(f"transaction:{txn_id}", 86400 * 30, str(txn_data))
    
    return {
        "success": True,
        "transaction_id": txn_id,
        "new_balance": new_balance
    }

@app.get("/wallet/balance/{user_id}")
async def get_wallet_balance(user_id: str):
    """Get wallet balance"""
    balance = float(redis_client.get(f"wallet:{user_id}") or "0")
    return {
        "user_id": user_id,
        "balance": balance
    }

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check"""
    health = {
        "status": "healthy",
        "service": "booking-payment",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "dependencies": {}
    }
    
    # Check Redis
    try:
        redis_client.ping()
        health["dependencies"]["redis"] = "healthy"
    except:
        health["dependencies"]["redis"] = "unhealthy"
        health["status"] = "degraded"
    
    # Check dependent services
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            await client.get(f"{CORE_API_URL}/health")
            health["dependencies"]["core-api"] = "healthy"
        except:
            health["dependencies"]["core-api"] = "unhealthy"
    
    return health

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8006))
    uvicorn.run(app, host="0.0.0.0", port=port)

"""
OTP-Based Authentication Endpoints
Phone number + OTP authentication for customers and drivers
"""

import random
import time
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import get_redis_client
import redis.asyncio as redis


router = APIRouter()


class OTPRequestModel(BaseModel):
    phone_number: str


class OTPVerifyModel(BaseModel):
    phone_number: str
    otp: str


class UserRegisterModel(BaseModel):
    phone_number: str
    first_name: str
    last_name: str
    email: str
    dob: str
    gender: str
    user_type: str = "CUSTOMER"


class DriverRegisterModel(BaseModel):
    phone_number: str
    first_name: str
    last_name: str
    email: str
    vehicle_number: str
    vehicle_type: str


@router.post("/login/otp/request")
async def request_otp(
    payload: OTPRequestModel,
    redis_client: redis.Redis = Depends(get_redis_client),
):
    """
    Request OTP for phone number
    
    Generates 6-digit OTP and stores in Redis (5 min TTL)
    """
    phone = payload.phone_number
    
    # Generate 6-digit OTP
    otp = str(random.randint(100000, 999999))
    
    # Store in Redis (5 minute expiry)
    otp_key = f"otp:{phone}"
    await redis_client.setex(otp_key, 300, otp)
    
    print(f"📱 OTP generated for {phone}: {otp}")
    
    # In production, send SMS via MSG91/Twilio
    # For dev, return OTP in response
    
    return {
        "success": True,
        "message": "OTP sent successfully",
        "otp": otp,  # Remove in production
        "phone_number": phone,
    }


@router.post("/login/otp/verify")
async def verify_otp(
    payload: OTPVerifyModel,
    redis_client: redis.Redis = Depends(get_redis_client),
    db: AsyncSession = Depends(get_db),
):
    """
    Verify OTP and return JWT token
    """
    phone = payload.phone_number
    otp = payload.otp
    
    # Get OTP from Redis
    otp_key = f"otp:{phone}"
    stored_otp = await redis_client.get(otp_key)
    
    if not stored_otp or stored_otp != otp:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    # Delete OTP after verification
    await redis_client.delete(otp_key)
    
    # Generate JWT token (simplified)
    token = f"jwt_token_{phone}_{int(time.time())}"
    
    print(f"✅ OTP verified for {phone}")
    
    return {
        "success": True,
        "token": token,
        "phone_number": phone,
    }


@router.get("/user/check")
async def check_user_registration(
    phone_number: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Check if user is registered
    """
    # In production, query database
    # For now, return false (new user)
    
    return {
        "registered": False,
        "phone_number": phone_number,
    }


@router.post("/register")
async def register_user(
    payload: UserRegisterModel,
    db: AsyncSession = Depends(get_db),
):
    """
    Register new customer
    """
    print(f"📝 Registering customer: {payload.first_name} {payload.last_name}")
    
    # In production, insert into database
    # For now, return success with token
    
    token = f"jwt_token_{payload.phone_number}_{int(time.time())}"
    
    return {
        "success": True,
        "message": "Registration successful",
        "token": token,
        "user": {
            "phone_number": payload.phone_number,
            "first_name": payload.first_name,
            "last_name": payload.last_name,
            "email": payload.email,
        },
    }


@router.post("/driver/register")
async def register_driver(
    payload: DriverRegisterModel,
    db: AsyncSession = Depends(get_db),
):
    """
    Register new driver with vehicle
    """
    print(f"📝 Registering driver: {payload.first_name} {payload.last_name}")
    print(f"   Vehicle: {payload.vehicle_number} ({payload.vehicle_type})")
    
    # In production, insert into database
    # Create driver record
    # Create vehicle record
    # Create FREE subscription
    
    token = f"jwt_token_{payload.phone_number}_{int(time.time())}"
    
    return {
        "success": True,
        "message": "Driver registration successful",
        "token": token,
        "driver": {
            "phone_number": payload.phone_number,
            "first_name": payload.first_name,
            "last_name": payload.last_name,
            "vehicle_number": payload.vehicle_number,
            "vehicle_type": payload.vehicle_type,
            "subscription": "FREE",
        },
    }


@router.post("/digilocker/initiate")
async def initiate_digilocker_verification():
    """
    Initiate DigiLocker OAuth flow for identity verification
    
    In production, this would:
    1. Generate a request_id and store in Redis
    2. Build OAuth URL with client_id, redirect_uri, state
    3. Return the authorization URL to frontend
    
    For now, returns mock data for UI flow testing
    """
    request_id = secrets.token_urlsafe(16)
    
    # Mock DigiLocker OAuth URL (in production this would be real)
    auth_url = f"https://digilocker.meity.gov.in/public/oauth2/1/authorize?client_id=MOCK&redirect_uri=http://localhost:3000/auth/callback&state={request_id}"
    
    return {
        "success": True,
        "request_id": request_id,
        "auth_url": auth_url,
        "message": "DigiLocker authorization initiated"
    }


class DigiLockerVerifyPayload(BaseModel):
    request_id: str
    code: str


@router.post("/digilocker/verify")
async def verify_digilocker_callback(payload: DigiLockerVerifyPayload):
    """
    Verify DigiLocker OAuth callback and fetch user details
    
    In production, this would:
    1. Exchange code for access_token
    2. Fetch issued documents (Aadhaar XML)
    3. Parse XML for name, DOB, gender
    4. Verify signature and authenticity
    5. Return verified data without storing
    
    For now, returns mock verified data for UI flow testing
    """
    
    # Mock verified identity data
    # In production, this would come from DigiLocker API
    verified_data = {
        "success": True,
        "verified": True,
        "name": "John Doe",
        "dob": "14/03/2000",
        "gender": "Male",
        "document_type": "Aadhaar",
        "verification_timestamp": datetime.utcnow().isoformat(),
        "message": "Identity verified successfully via DigiLocker"
    }
    
    return verified_data

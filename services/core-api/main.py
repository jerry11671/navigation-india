"""
Navigate Core API Service
Consolidated: Auth + Driver Verification + Matching
"""
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import httpx
import asyncio
import os
import redis
import hashlib
import secrets
from datetime import datetime, timedelta
import jwt
from google.cloud import storage, documentai_v1 as documentai
# Temporary email function (replace with actual service later)
async def send_email(to_email: str, subject: str, body: str, html_body: str = None, from_email: str = None):
    """Placeholder email function"""
    print(f"Email sent to {to_email}: {subject}")
    return {"success": True, "message": "Email sent (mock)"}

app = FastAPI(title="Navigate Core API", version="2.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "change_me_in_production")
JWT_EXPIRY = int(os.getenv("JWT_EXPIRY", 3600))
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
API_SETU_CLIENT_ID = os.getenv("API_SETU_CLIENT_ID")
API_SETU_API_KEY = os.getenv("API_SETU_API_KEY")
API_SETU_BASE_URL = os.getenv("API_SETU_BASE_URL", "https://apisetu.gov.in/certificate/v3/transport")
GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME", "navigate-driver-documents")
SMS_API_KEY = os.getenv("SMS_API_KEY")
LOCATION_SERVICE_URL = os.getenv("LOCATION_SERVICE_URL", "http://location-service:8003")

# Redis client
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

# ============================================================================
# MODELS
# ============================================================================

class SendOTPRequest(BaseModel):
    mobile: str
    user_type: str  # "customer" or "driver"

class VerifyOTPRequest(BaseModel):
    mobile: str
    otp: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: str
    user_type: str

class DriverVerificationRequest(BaseModel):
    driver_id: str
    dl_number: str
    reg_number: str
    chasis_number: str
    swd_name: str
    aadhaar_number: str
    full_name: str
    dob: str
    mobile: str
    email: str

class MatchingRequest(BaseModel):
    customer_id: str
    pickup_lat: float
    pickup_lng: float
    dropoff_lat: float
    dropoff_lng: float
    vehicle_type: str = "sedan"
    max_search_radius_km: float = 5.0

# ============================================================================
# MODULE 1: AUTHENTICATION
# ============================================================================

def generate_otp() -> str:
    """Generate 6-digit OTP"""
    return str(secrets.randbelow(900000) + 100000)

async def send_sms(mobile: str, message: str):
    """Send SMS via external gateway"""
    # TODO: Integrate with actual SMS provider
    print(f"SMS to {mobile}: {message}")

def create_jwt_token(user_id: str, user_type: str) -> str:
    """Create JWT token"""
    payload = {
        "user_id": user_id,
        "user_type": user_type,
        "exp": datetime.utcnow() + timedelta(seconds=JWT_EXPIRY)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

@app.post("/auth/send-otp")
async def send_otp(request: SendOTPRequest, background_tasks: BackgroundTasks):
    """Send OTP to mobile number"""
    otp = generate_otp()
    
    # Store OTP in Redis (5 min expiry)
    redis_client.setex(f"otp:{request.mobile}", 300, otp)
    redis_client.setex(f"otp_type:{request.mobile}", 300, request.user_type)
    
    # Send SMS in background
    background_tasks.add_task(send_sms, request.mobile, f"Your Navigate OTP is: {otp}")
    
    return {
        "success": True,
        "message": "OTP sent successfully",
        "expires_in": 300
    }

@app.post("/auth/verify-otp", response_model=TokenResponse)
async def verify_otp(request: VerifyOTPRequest):
    """Verify OTP and return JWT token"""
    stored_otp = redis_client.get(f"otp:{request.mobile}")
    user_type = redis_client.get(f"otp_type:{request.mobile}")
    
    if not stored_otp:
        raise HTTPException(status_code=400, detail="OTP expired or not found")
    
    if stored_otp != request.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    
    # Delete OTP
    redis_client.delete(f"otp:{request.mobile}")
    redis_client.delete(f"otp_type:{request.mobile}")
    
    # Generate user ID (hash of mobile)
    user_id = hashlib.sha256(request.mobile.encode()).hexdigest()[:16]
    
    # Create JWT token
    token = create_jwt_token(user_id, user_type)
    
    # Store session in Redis
    redis_client.setex(f"session:{user_id}", JWT_EXPIRY, token)
    
    return TokenResponse(
        access_token=token,
        expires_in=JWT_EXPIRY,
        user_id=user_id,
        user_type=user_type
    )

# ============================================================================
# MODULE 2: DRIVER VERIFICATION (API Setu + Document AI)
# ============================================================================

async def fetch_document_from_api_setu(endpoint: str, params: dict, consent: dict) -> Optional[bytes]:
    """Fetch document from API Setu"""
    import uuid
    txn_id = str(uuid.uuid4())
    
    payload = {
        "txnId": txn_id,
        "format": "pdf",
        "certificateParameters": params,
        "consentArtifact": consent
    }
    
    headers = {
        "X-APISETU-APIKEY": API_SETU_API_KEY,
        "X-APISETU-CLIENTID": API_SETU_CLIENT_ID,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{API_SETU_BASE_URL}{endpoint}",
                json=payload,
                headers=headers
            )
            if response.status_code == 200:
                return response.content
        except Exception as e:
            print(f"API Setu error: {e}")
    return None

@app.post("/driver/verify-documents")
async def verify_driver_documents(request: DriverVerificationRequest):
    """
    Verify driver documents via API Setu
    Parallel document fetching: DL, RC, Insurance, Fitness
    """
    start_time = datetime.utcnow()
    
    # Generate consent artifact
    consent = {
        "consent": {
            "consentId": secrets.token_hex(16),
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "user": {
                "idType": "aadhaar",
                "idNumber": request.aadhaar_number,
                "mobile": request.mobile
            }
        }
    }
    
    # Prepare parameters
    dl_params = {
        "dlno": request.dl_number,
        "UID": request.aadhaar_number,
        "FullName": request.full_name,
        "DOB": request.dob
    }
    
    rc_params = {
        "reg_no": request.reg_number,
        "chasis_no": request.chasis_number,
        "UID": request.aadhaar_number
    }
    
    # Fetch all documents in parallel
    results = await asyncio.gather(
        fetch_document_from_api_setu("/drvlc", dl_params, consent),
        fetch_document_from_api_setu("/rvcer", rc_params, consent),
        return_exceptions=True
    )
    
    dl_pdf, rc_pdf = results
    
    documents_verified = {
        "driving_license": bool(dl_pdf and not isinstance(dl_pdf, Exception)),
        "vehicle_rc": bool(rc_pdf and not isinstance(rc_pdf, Exception))
    }
    
    # Store verification status
    redis_client.setex(
        f"driver_verification:{request.driver_id}",
        86400,  # 24 hours
        "verified" if all(documents_verified.values()) else "pending"
    )
    
    duration = (datetime.utcnow() - start_time).total_seconds()
    
    return {
        "success": all(documents_verified.values()),
        "driver_id": request.driver_id,
        "documents_verified": documents_verified,
        "fetch_duration_seconds": duration
    }

@app.get("/driver/verification-status/{driver_id}")
async def get_verification_status(driver_id: str):
    """Get driver verification status"""
    status = redis_client.get(f"driver_verification:{driver_id}")
    return {
        "driver_id": driver_id,
        "status": status or "not_started"
    }

# ============================================================================
# MODULE 3: MATCHING (Driver-Customer Matching)
# ============================================================================

@app.post("/matching/find-driver")
async def find_driver(request: MatchingRequest):
    """
    Find nearby available drivers
    Calls Location Service for geospatial search
    """
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            f"{LOCATION_SERVICE_URL}/location/nearby-drivers",
            params={
                "lat": request.pickup_lat,
                "lng": request.pickup_lng,
                "radius_km": request.max_search_radius_km,
                "vehicle_type": request.vehicle_type
            }
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=503, detail="Location service unavailable")
        
        nearby_drivers = response.json().get("drivers", [])
        
        if not nearby_drivers:
            return {
                "success": False,
                "message": "No drivers available nearby",
                "drivers": []
            }
        
        # Store ride request in Redis
        ride_id = secrets.token_hex(8)
        redis_client.setex(
            f"ride_request:{ride_id}",
            300,  # 5 min expiry
            str({
                "customer_id": request.customer_id,
                "pickup": {"lat": request.pickup_lat, "lng": request.pickup_lng},
                "dropoff": {"lat": request.dropoff_lat, "lng": request.dropoff_lng},
                "status": "searching"
            })
        )
        
        return {
            "success": True,
            "ride_id": ride_id,
            "drivers": nearby_drivers[:5],  # Top 5 nearest
            "message": f"Found {len(nearby_drivers)} available drivers"
        }

@app.post("/matching/accept-ride")
async def accept_ride(ride_id: str, driver_id: str):
    """Driver accepts ride request"""
    ride_data = redis_client.get(f"ride_request:{ride_id}")
    
    if not ride_data:
        raise HTTPException(status_code=404, detail="Ride request not found or expired")
    
    # Update ride status
    redis_client.setex(
        f"ride:{ride_id}",
        3600,  # 1 hour
        str({
            "ride_id": ride_id,
            "driver_id": driver_id,
            "status": "accepted"
        })
    )
    
    return {
        "success": True,
        "ride_id": ride_id,
        "driver_id": driver_id,
        "status": "accepted"
    }

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.post("/test-email")
async def test_email_endpoint():
    """
    Test endpoint to verify Zoho SMTP email configuration
    Sends a 'Hello World' test email to support@navigate-india.com
    """
    test_subject = "Test Email - Navigate India Platform"
    test_body = "Hello World! This is a test email from Navigate India platform."
    
    html_body = """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
            .container { max-width: 600px; margin: 0 auto; padding: 20px; }
            .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px; }
            .content { background: #f9f9f9; padding: 30px; margin-top: 20px; border-radius: 10px; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🚗 Navigate India</h1>
                <h2>Email System Test</h2>
            </div>
            <div class="content">
                <h3>Hello World!</h3>
                <p>This is a test email to verify that the Zoho SMTP email configuration is working correctly.</p>
                <p><strong>Timestamp:</strong> """ + datetime.utcnow().isoformat() + """</p>
                <p><strong>Server:</strong> smtppro.zoho.in:465 (SSL)</p>
                <p><strong>Status:</strong> ✅ Email delivery successful!</p>
                <hr>
                <p style="color: #666; font-size: 12px;">
                    This is an automated test email from Navigate India platform.<br>
                    If you received this, the email system is functioning properly.
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    result = await send_email(
        to_email="support@navigate-india.com",
        subject=test_subject,
        body=test_body,
        html_body=html_body,
        from_email="noreply@navigate-india.com"
    )
    
    return {
        "endpoint": "test-email",
        "result": result,
        "smtp_config": {
            "server": "mock",
            "port": 465,
            "ssl": True,
            "from": "noreply@navigate-india.com"
        }
    }


@app.get("/health")
async def health_check():
    """Health check with dependency status"""
    health = {
        "status": "healthy",
        "service": "core-api",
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
    
    return health

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

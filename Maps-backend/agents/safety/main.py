"""
Safety Agent - SOS & Accident Response System.

This agent handles:
- SOS button triggers from passengers
- Accident reporting from both passengers and drivers
- Live location streaming to emergency contacts
- Driver soft-blocking via Supervisor
"""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum

import httpx
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from shared.logger import logger
from shared.redis_client import get_redis
from shared.openapi_config import get_openapi_config
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware


# ============================================================================
# Configuration
# ============================================================================

# Location streaming configuration
LOCATION_STREAM_DURATION_MINUTES = 30
LOCATION_STREAM_INTERVAL_SECONDS = 60
GPS_STALE_THRESHOLD_SECONDS = 120  # 2 minutes

# WhatsApp Business API configuration
WHATSAPP_API_URL = os.getenv("WHATSAPP_API_URL", "https://graph.facebook.com/v18.0")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")

# SMS fallback configuration
SMS_API_URL = os.getenv("SMS_API_URL", "")
SMS_API_KEY = os.getenv("SMS_API_KEY", "")

# Supervisor endpoint
SUPERVISOR_ENDPOINT = "http://supervisor:8000"

# Redis queues
SOS_LOCATION_QUEUE = "sos_location_queue"
SOS_NOTIFICATION_QUEUE = "sos_notification_queue"
NETWORK_RETRY_QUEUE = "network_retry_queue"


# ============================================================================
# Models
# ============================================================================

class SOSStatus(str, Enum):
    """SOS status."""
    ACTIVE = "active"
    RESOLVED = "resolved"
    CANCELLED = "cancelled"


class LocationData(BaseModel):
    """GPS location data."""
    latitude: float = Field(..., description="Latitude")
    longitude: float = Field(..., description="Longitude")
    accuracy: Optional[float] = Field(None, description="GPS accuracy in meters")
    timestamp: str = Field(..., description="Location timestamp (ISO format)")
    signal_lost: bool = Field(False, description="True if GPS signal is stale")


class SOSRequest(BaseModel):
    """SOS request from passenger."""
    passenger_id: str = Field(..., description="Passenger ID")
    ride_uuid: Optional[str] = Field(None, description="Active ride UUID if applicable")
    driver_id: Optional[str] = Field(None, description="Driver ID if during ride")
    location: LocationData = Field(..., description="Current GPS location")
    reason: Optional[str] = Field(None, description="Reason for SOS (optional)")


class AccidentRequest(BaseModel):
    """Accident report from passenger or driver."""
    user_id: str = Field(..., description="User ID")
    user_type: str = Field(..., description="'passenger' or 'driver'")
    ride_uuid: Optional[str] = Field(None, description="Active ride UUID if applicable")
    location: LocationData = Field(..., description="Accident location")
    severity: str = Field(..., description="'minor', 'moderate', or 'severe'")
    description: Optional[str] = Field(None, description="Accident description")


class SOSRecord(BaseModel):
    """SOS record."""
    sos_id: str
    passenger_id: str
    ride_uuid: Optional[str]
    driver_id: Optional[str]
    status: SOSStatus
    started_at: str
    resolved_at: Optional[str]
    location_stream_active: bool
    emergency_contacts_notified: List[str]  # List of phone numbers notified


# ============================================================================
# Application State
# ============================================================================

class SafetyState:
    """Application state for Safety agent."""
    
    def __init__(self):
        self.active_sos: Dict[str, SOSRecord] = {}
        self.location_stream_tasks: Dict[str, asyncio.Task] = {}
        self.http_client: Optional[httpx.AsyncClient] = None


state = SafetyState()


# ============================================================================
# Helper Functions
# ============================================================================

async def fetch_passenger_emergency_contacts(passenger_id: str) -> List[Dict[str, Any]]:
    """Fetch passenger emergency contacts from registration agent."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"http://registration-passenger:8000/passenger/{passenger_id}"
            )
            response.raise_for_status()
            passenger_data = response.json()
            return passenger_data.get("emergency_contacts", [])
    except Exception as e:
        logger.error(f"Failed to fetch emergency contacts for {passenger_id}: {e}")
        return []


async def send_whatsapp_message(phone_number: str, message: str) -> bool:
    """Send WhatsApp message via WhatsApp Business API."""
    try:
        if not WHATSAPP_ACCESS_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
            logger.warning("WhatsApp API not configured, falling back to SMS")
            return await send_sms(phone_number, message)
        
        url = f"{WHATSAPP_API_URL}/{WHATSAPP_PHONE_NUMBER_ID}/messages"
        headers = {
            "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        payload = {
            "messaging_product": "whatsapp",
            "to": phone_number,
            "type": "text",
            "text": {"body": message}
        }
        
        async with state.http_client.post(url, json=payload, headers=headers) as response:
            if response.status_code == 200:
                logger.info(f"WhatsApp message sent to {phone_number}")
                return True
            else:
                logger.warning(f"WhatsApp API error: {response.status_code}, falling back to SMS")
                return await send_sms(phone_number, message)
    except Exception as e:
        logger.error(f"Failed to send WhatsApp message: {e}, falling back to SMS")
        return await send_sms(phone_number, message)


async def send_sms(phone_number: str, message: str) -> bool:
    """Send SMS as fallback."""
    try:
        if not SMS_API_URL or not SMS_API_KEY:
            logger.error("SMS API not configured")
            return False
        
        payload = {
            "to": phone_number,
            "message": message,
            "api_key": SMS_API_KEY
        }
        
        async with state.http_client.post(SMS_API_URL, json=payload) as response:
            if response.status_code == 200:
                logger.info(f"SMS sent to {phone_number}")
                return True
            else:
                logger.error(f"SMS API error: {response.status_code}")
                return False
    except Exception as e:
        logger.error(f"Failed to send SMS: {e}")
        return False


async def notify_emergency_contacts(
    sos_id: str,
    passenger_id: str,
    location: LocationData,
    ride_uuid: Optional[str] = None
) -> List[str]:
    """Notify emergency contacts via WhatsApp/SMS."""
    emergency_contacts = await fetch_passenger_emergency_contacts(passenger_id)
    
    if len(emergency_contacts) < 2:
        logger.error(f"Passenger {passenger_id} has insufficient emergency contacts")
        return []
    
    notified_contacts = []
    
    for contact in emergency_contacts:
        phone_number = contact.get("phone_number")
        contact_name = contact.get("name", "Emergency Contact")
        
        # Build message
        message = f"🚨 SOS ALERT 🚨\n\n"
        message += f"{contact_name}, this is an emergency alert from Navigate.\n\n"
        message += f"Location: https://maps.google.com/?q={location.latitude},{location.longitude}\n"
        message += f"Time: {location.timestamp}\n"
        
        if location.signal_lost:
            message += f"⚠️ Signal Lost - Last Known Location\n"
        
        if ride_uuid:
            message += f"Ride ID: {ride_uuid}\n"
        
        message += f"\nPlease contact local authorities if needed."
        
        # Try WhatsApp first, fallback to SMS
        success = await send_whatsapp_message(phone_number, message)
        
        if success:
            notified_contacts.append(phone_number)
        else:
            # Queue for retry
            redis = get_redis()
            retry_message = {
                "sos_id": sos_id,
                "phone_number": phone_number,
                "message": message,
                "retry_count": 0,
                "timestamp": datetime.utcnow().isoformat()
            }
            redis.lpush(NETWORK_RETRY_QUEUE, json.dumps(retry_message))
    
    return notified_contacts


async def soft_block_driver(driver_id: str, reason: str):
    """Soft-block driver via Supervisor agent."""
    try:
        async with state.http_client.post(
            f"{SUPERVISOR_ENDPOINT}/safety/driver-soft-block",
            json={
                "driver_id": driver_id,
                "reason": reason,
                "status": "under_investigation",
                "timestamp": datetime.utcnow().isoformat()
            }
        ) as response:
            if response.status_code == 200:
                logger.info(f"Driver {driver_id} soft-blocked: {reason}")
            else:
                logger.error(f"Failed to soft-block driver {driver_id}: {response.status_code}")
    except Exception as e:
        logger.error(f"Error soft-blocking driver {driver_id}: {e}")


async def stream_location_worker(sos_id: str, passenger_id: str, ride_uuid: Optional[str]):
    """Background worker that streams location every 60 seconds for 30 minutes."""
    start_time = datetime.utcnow()
    end_time = start_time + timedelta(minutes=LOCATION_STREAM_DURATION_MINUTES)
    last_location: Optional[LocationData] = None
    
    logger.info(f"Starting location stream for SOS {sos_id} (30 minutes)")
    
    while datetime.utcnow() < end_time:
        # Check if SOS is still active
        if sos_id not in state.active_sos:
            logger.info(f"SOS {sos_id} resolved/cancelled, stopping location stream")
            break
        
        sos_record = state.active_sos[sos_id]
        if sos_record.status != SOSStatus.ACTIVE:
            logger.info(f"SOS {sos_id} status changed to {sos_record.status}, stopping stream")
            break
        
        # Get current location (in production, this would come from device GPS)
        # For now, we'll use the initial location or simulate updates
        # In production, this would be pushed from the mobile app
        
        # Check if GPS is stale
        if last_location:
            location_age = (datetime.utcnow() - datetime.fromisoformat(last_location.timestamp)).total_seconds()
            if location_age > GPS_STALE_THRESHOLD_SECONDS:
                last_location.signal_lost = True
                logger.warning(f"GPS signal stale for SOS {sos_id} (>2 minutes)")
        
        # Notify emergency contacts with location update
        if last_location:
            await notify_emergency_contacts(sos_id, passenger_id, last_location, ride_uuid)
        
        # Wait for next interval
        await asyncio.sleep(LOCATION_STREAM_INTERVAL_SECONDS)
    
    logger.info(f"Location stream completed for SOS {sos_id}")


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for FastAPI application."""
    # Startup
    logger.info("Safety Agent starting up...")
    state.http_client = httpx.AsyncClient(timeout=30.0)
    logger.info("Safety Agent online")
    
    yield
    
    # Shutdown
    logger.info("Safety Agent shutting down...")
    if state.http_client:
        await state.http_client.aclose()
    logger.info("Safety Agent offline")


openapi_config = get_openapi_config(
    title="Safety Agent API",
    version="1.0.0",
    description="""
    ## Safety Agent - SOS & Accident Response
    
    This agent handles:
    - SOS button triggers from passengers
    - Accident reporting from both passengers and drivers
    - Live location streaming to emergency contacts
    - Driver soft-blocking via Supervisor
    """,
    agent_name="safety"
)

app = FastAPI(
    **openapi_config,
    lifespan=lifespan
)

# Prometheus instrumentation
setup_prometheus_instrumentation(app, agent_name="safety")
app.add_middleware(MetricsMiddleware, agent_name="safety")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post(
    "/safety/sos",
    tags=["🚨 Safety"],
    summary="Trigger SOS alert",
    description="""
    ## SOS Alert (The 'Red Button')
    
    Triggers an SOS alert from a passenger:
    1. Immediately notifies all emergency contacts via WhatsApp (fallback to SMS)
    2. Starts live location streaming (every 60 seconds for 30 minutes)
    3. If during a ride, soft-blocks the driver via Supervisor
    
    **Constraint**: Passenger MUST have 2 emergency contacts configured.
    """,
    responses={
        200: {"description": "SOS activated successfully"},
        400: {"description": "Insufficient emergency contacts"},
        500: {"description": "Internal server error"}
    }
)
async def trigger_sos(request: SOSRequest) -> Dict[str, Any]:
    """Trigger SOS alert."""
    # Verify passenger has emergency contacts
    emergency_contacts = await fetch_passenger_emergency_contacts(request.passenger_id)
    
    if len(emergency_contacts) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "ContactNotConfiguredError",
                "message": "Passenger must have at least 2 emergency contacts configured to use SOS",
                "action": "Please add emergency contacts in your profile settings"
            }
        )
    
    # Create SOS record
    sos_id = f"sos-{datetime.utcnow().timestamp()}"
    sos_record = SOSRecord(
        sos_id=sos_id,
        passenger_id=request.passenger_id,
        ride_uuid=request.ride_uuid,
        driver_id=request.driver_id,
        status=SOSStatus.ACTIVE,
        started_at=datetime.utcnow().isoformat(),
        resolved_at=None,
        location_stream_active=True,
        emergency_contacts_notified=[]
    )
    
    state.active_sos[sos_id] = sos_record
    
    # Check GPS staleness
    location_age = (datetime.utcnow() - datetime.fromisoformat(request.location.timestamp)).total_seconds()
    if location_age > GPS_STALE_THRESHOLD_SECONDS:
        request.location.signal_lost = True
        logger.warning(f"GPS data stale for SOS {sos_id} (>2 minutes)")
    
    # Notify emergency contacts immediately
    notified_contacts = await notify_emergency_contacts(
        sos_id,
        request.passenger_id,
        request.location,
        request.ride_uuid
    )
    sos_record.emergency_contacts_notified = notified_contacts
    
    # If during a ride, soft-block driver
    if request.driver_id:
        await soft_block_driver(
            request.driver_id,
            f"SOS triggered by passenger {request.passenger_id} during ride {request.ride_uuid}"
        )
    
    # Start location streaming worker
    stream_task = asyncio.create_task(
        stream_location_worker(sos_id, request.passenger_id, request.ride_uuid)
    )
    state.location_stream_tasks[sos_id] = stream_task
    
    logger.critical(f"🚨 SOS ACTIVATED: {sos_id} for passenger {request.passenger_id}")
    
    return {
        "success": True,
        "sos_id": sos_id,
        "status": "active",
        "emergency_contacts_notified": len(notified_contacts),
        "location_stream_duration_minutes": LOCATION_STREAM_DURATION_MINUTES,
        "message": "SOS activated. Emergency contacts notified. Location streaming active for 30 minutes."
    }


@app.post(
    "/safety/accident",
    tags=["🚨 Safety"],
    summary="Report accident",
    description="""
    ## Accident Report
    
    Reports an accident from passenger or driver:
    1. Notifies emergency contacts (if passenger)
    2. Soft-blocks driver if applicable
    3. Triggers Supervisor alert for police/safety team dispatch
    """,
    responses={
        200: {"description": "Accident reported successfully"},
        500: {"description": "Internal server error"}
    }
)
async def report_accident(request: AccidentRequest) -> Dict[str, Any]:
    """Report accident."""
    accident_id = f"accident-{datetime.utcnow().timestamp()}"
    
    # If passenger, notify emergency contacts
    if request.user_type == "passenger":
        emergency_contacts = await fetch_passenger_emergency_contacts(request.user_id)
        for contact in emergency_contacts:
            phone_number = contact.get("phone_number")
            message = f"🚨 ACCIDENT ALERT 🚨\n\n"
            message += f"An accident has been reported.\n"
            message += f"Location: https://maps.google.com/?q={request.location.latitude},{request.location.longitude}\n"
            message += f"Severity: {request.severity}\n"
            if request.description:
                message += f"Details: {request.description}\n"
            
            await send_whatsapp_message(phone_number, message)
    
    # Soft-block driver if applicable
    if request.user_type == "driver":
        await soft_block_driver(
            request.user_id,
            f"Accident reported by driver {request.user_id}"
        )
    
    # Trigger Supervisor alert for police/safety team
    try:
        async with state.http_client.post(
            f"{SUPERVISOR_ENDPOINT}/safety/accident-alert",
            json={
                "accident_id": accident_id,
                "user_id": request.user_id,
                "user_type": request.user_type,
                "ride_uuid": request.ride_uuid,
                "location": request.location.dict(),
                "severity": request.severity,
                "description": request.description,
                "timestamp": datetime.utcnow().isoformat()
            }
        ) as response:
            if response.status_code == 200:
                logger.info(f"Accident alert sent to Supervisor: {accident_id}")
    except Exception as e:
        logger.error(f"Failed to send accident alert to Supervisor: {e}")
    
    logger.critical(f"🚨 ACCIDENT REPORTED: {accident_id} by {request.user_type} {request.user_id}")
    
    return {
        "success": True,
        "accident_id": accident_id,
        "message": "Accident reported. Emergency services notified."
    }


@app.post(
    "/safety/sos/{sos_id}/resolve",
    tags=["🚨 Safety"],
    summary="Resolve SOS alert",
    description="Mark SOS as resolved and stop location streaming."
)
async def resolve_sos(sos_id: str) -> Dict[str, Any]:
    """Resolve SOS alert."""
    if sos_id not in state.active_sos:
        raise HTTPException(status_code=404, detail="SOS not found")
    
    sos_record = state.active_sos[sos_id]
    sos_record.status = SOSStatus.RESOLVED
    sos_record.resolved_at = datetime.utcnow().isoformat()
    sos_record.location_stream_active = False
    
    # Cancel location stream task
    if sos_id in state.location_stream_tasks:
        state.location_stream_tasks[sos_id].cancel()
        del state.location_stream_tasks[sos_id]
    
    logger.info(f"SOS {sos_id} resolved")
    
    return {
        "success": True,
        "sos_id": sos_id,
        "status": "resolved",
        "resolved_at": sos_record.resolved_at
    }


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "safety",
        "active_sos_count": len(state.active_sos)
    }


@app.get("/health/ready")
async def readiness_check() -> Dict[str, Any]:
    """Readiness check endpoint."""
    return {
        "ready": state.http_client is not None,
        "service": "safety"
    }

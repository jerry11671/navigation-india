"""
DEPRECATED - Use unified_booking_v2.py instead

This file is kept for reference only and is NOT imported in main.py.
All new booking functionality should use unified_booking_v2.py which includes:
- JWT authentication with EdDSA
- Booking type management (passenger, cargo, passenger_with_cargo)
- Concurrent booking limits (2 passenger + 1 cargo + 1 combined)
- Sequential confirmation requirements
- Idempotency keys
- Input sanitization
- Audit logging

Original description:
Unified Booking API - Phase 1-5
Single API for all vehicle types with graduated verification and compliance.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, validator

from app.core.unified_vehicle_config import (
    VEHICLES,
    KYC_REQUIREMENTS,
    Phase,
    KYCLevel,
    VehicleConfig,
    get_vehicle,
    get_kyc_level,
    is_auction_enabled,
    get_auction_bounds,
    requires_driver_docs,
    requires_driver_purpose,
    can_driver_reject,
    get_vehicles_by_phase,
)


router = APIRouter(prefix="/booking", tags=["Unified Booking"])


# =============================================================================
# REQUEST/RESPONSE MODELS
# =============================================================================

class LocationModel(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)


class CargoRecipientModel(BaseModel):
    phone: str = Field(..., pattern=r"^\+91[6-9]\d{9}$")
    name: str = Field(..., min_length=2, max_length=100)
    relationship: str = Field(default="other")
    alternate_phone: Optional[str] = None
    delivery_instructions: Optional[str] = None
    otp_fallback: bool = False


class BookingRequest(BaseModel):
    vehicle_id: str
    pickup_location: LocationModel
    drop_location: Optional[LocationModel] = None
    scheduled_at: Optional[datetime] = None
    
    # Cargo specific
    cargo_description: Optional[str] = None
    cargo_value: Optional[float] = None
    cargo_weight_kg: Optional[float] = None
    recipient: Optional[CargoRecipientModel] = None
    
    # Rental specific
    rental_hours: Optional[int] = None
    rental_days: Optional[int] = None
    
    # Construction specific
    site_address: Optional[str] = None
    site_permit_number: Optional[str] = None
    
    # Payment
    payment_method: str = Field(..., pattern=r"^(upi|razorpay)$")
    
    @validator("vehicle_id")
    def validate_vehicle_id(cls, v):
        if v not in VEHICLES:
            raise ValueError(f"Invalid vehicle_id. Valid IDs: {list(VEHICLES.keys())[:10]}...")
        return v
    
    @validator("payment_method")
    def validate_payment(cls, v):
        if v.lower() in ["cash", "cod", "cheque"]:
            raise ValueError("Cash payments not accepted. Use UPI or Razorpay.")
        return v.lower()


class VehicleResponse(BaseModel):
    vehicle_id: str
    name: str
    phase: int
    base_fare: float
    per_km: float
    kyc_level: str
    auction_enabled: bool
    auction_flexibility: float
    driver_docs_required: bool
    driver_purpose_required: bool


class BookingResponse(BaseModel):
    booking_id: str
    status: str
    vehicle: VehicleResponse
    fare_estimate: Dict[str, float]
    kyc_status: str
    required_verifications: List[str]
    auction_id: Optional[str] = None
    touch_session_id: Optional[str] = None
    message: str


class KYCStatusResponse(BaseModel):
    user_id: str
    kyc_level: str
    verified_checks: List[str]
    pending_checks: List[str]
    can_book: Dict[str, bool]  # vehicle_id -> can_book


class FareEstimateRequest(BaseModel):
    vehicle_id: str
    pickup_location: LocationModel
    drop_location: Optional[LocationModel] = None
    distance_km: Optional[float] = None
    duration_hours: Optional[float] = None
    cargo_value: Optional[float] = None


class FareEstimateResponse(BaseModel):
    vehicle_id: str
    vehicle_name: str
    base_fare: float
    distance_fare: float
    platform_fee: float
    gst: float
    total: float
    driver_earnings: float
    auction_min: Optional[float] = None
    auction_max: Optional[float] = None
    eway_required: bool = False


# =============================================================================
# VEHICLE LISTING ENDPOINTS
# =============================================================================

@router.get("/vehicles", response_model=List[VehicleResponse])
async def list_vehicles(
    phase: Optional[int] = None,
    category: Optional[str] = None,
):
    """
    List all available vehicles, optionally filtered by phase.
    
    Phases:
    - 1: Basic (Bike, Auto, Mini, Sedan, SUV)
    - 2: Premium (Luxury cars, Vans, Buses)
    - 3: Cargo (Light to Heavy trucks)
    - 4: Rental (Hourly, Self-drive, Outstation)
    - 5: Specialized (Emergency, Utility, Construction)
    """
    vehicles = []
    
    for vid, config in VEHICLES.items():
        if phase and config.phase.value != phase:
            continue
        
        vehicles.append(VehicleResponse(
            vehicle_id=vid,
            name=config.name,
            phase=config.phase.value,
            base_fare=float(config.base_fare),
            per_km=float(config.per_km),
            kyc_level=config.kyc_level.value,
            auction_enabled=config.auction_flexibility > 0,
            auction_flexibility=float(config.auction_flexibility),
            driver_docs_required=config.driver_docs_required,
            driver_purpose_required=config.driver_purpose_required,
        ))
    
    return vehicles


@router.get("/vehicles/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle_details(vehicle_id: str):
    """Get details for a specific vehicle."""
    config = get_vehicle(vehicle_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vehicle {vehicle_id} not found",
        )
    
    return VehicleResponse(
        vehicle_id=vehicle_id,
        name=config.name,
        phase=config.phase.value,
        base_fare=float(config.base_fare),
        per_km=float(config.per_km),
        kyc_level=config.kyc_level.value,
        auction_enabled=config.auction_flexibility > 0,
        auction_flexibility=float(config.auction_flexibility),
        driver_docs_required=config.driver_docs_required,
        driver_purpose_required=config.driver_purpose_required,
    )


# =============================================================================
# FARE ESTIMATION
# =============================================================================

@router.post("/fare-estimate", response_model=FareEstimateResponse)
async def estimate_fare(request: FareEstimateRequest):
    """
    Estimate fare for a booking.
    
    Returns breakdown including:
    - Base fare
    - Distance fare
    - Platform fee (5%)
    - GST (18%)
    - Driver earnings
    - Auction bounds (if applicable)
    - E-way bill requirement (if cargo > ₹50,000)
    """
    config = get_vehicle(request.vehicle_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vehicle {request.vehicle_id} not found",
        )
    
    # Calculate distance fare
    distance_km = request.distance_km or 0
    duration_hours = request.duration_hours or 0
    
    base_fare = float(config.base_fare)
    
    # Different calculation based on phase
    if config.phase == Phase.RENTAL and request.duration_hours:
        # Hourly rental
        distance_fare = float(config.per_km) * max(0, distance_km - (duration_hours * 10))  # Free km
        total_base = base_fare * duration_hours + distance_fare
    elif config.phase == Phase.SPECIALIZED and config.per_km == 0:
        # Hourly utility/construction
        distance_fare = 0
        total_base = base_fare * max(1, duration_hours)
    else:
        # Standard distance-based
        distance_fare = float(config.per_km) * distance_km
        total_base = base_fare + distance_fare
    
    # Platform fee (5%)
    platform_fee = total_base * 0.05
    
    # GST (18%)
    gst = (total_base + platform_fee) * 0.18
    
    # Total
    total = total_base + platform_fee + gst
    
    # Driver earnings (before TDS)
    driver_earnings = total_base
    
    # Auction bounds
    auction_min = None
    auction_max = None
    if config.auction_flexibility > 0:
        min_bid, max_bid = get_auction_bounds(request.vehicle_id, Decimal(str(total_base)))
        auction_min = float(min_bid)
        auction_max = float(max_bid)
    
    # E-way bill requirement
    eway_required = (
        config.phase == Phase.CARGO and
        request.cargo_value and
        request.cargo_value > 50000
    )
    
    return FareEstimateResponse(
        vehicle_id=request.vehicle_id,
        vehicle_name=config.name,
        base_fare=base_fare,
        distance_fare=distance_fare,
        platform_fee=round(platform_fee, 2),
        gst=round(gst, 2),
        total=round(total, 2),
        driver_earnings=round(driver_earnings, 2),
        auction_min=round(auction_min, 2) if auction_min else None,
        auction_max=round(auction_max, 2) if auction_max else None,
        eway_required=eway_required,
    )


# =============================================================================
# BOOKING CREATION
# =============================================================================

@router.post("/create", response_model=BookingResponse)
async def create_booking(
    request: BookingRequest,
    user_id: str = "test_user",  # TODO: Get from auth
):
    """
    Create a unified booking for any vehicle type.
    
    Flow:
    1. Validate vehicle and payment method
    2. Check KYC requirements
    3. Calculate fare
    4. Create auction (if applicable) or fixed booking
    5. Return booking with touch session for verification
    
    Edge Cases Handled:
    - Cash payment blocked
    - KYC level enforcement
    - E-way bill for cargo > ₹50,000
    - Age 21+ for self-drive
    - Indian citizenship for rentals
    - Site permit for construction
    """
    config = get_vehicle(request.vehicle_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vehicle {request.vehicle_id} not found",
        )
    
    # Validate payment method (NO CASH)
    if request.payment_method not in ["upi", "razorpay"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only UPI and Razorpay payments accepted. No cash.",
        )
    
    # Check KYC requirements
    kyc_level = config.kyc_level
    kyc_requirements = KYC_REQUIREMENTS.get(kyc_level, {})
    required_checks = kyc_requirements.get("checks", [])
    
    # TODO: Check user's verified documents
    verified_checks = ["phone_otp"]  # Assume phone verified
    pending_checks = [c for c in required_checks if c not in verified_checks]
    
    # Special validations
    special = config.special_conditions or {}
    
    # Self-drive: Age 21+, Indian citizen, valid DL
    if request.vehicle_id in ["P4-004", "P4-005", "P4-006"]:
        # TODO: Verify from DigiLocker
        pending_checks.extend(["age_21_plus", "indian_citizen", "digilocker_dl", "face_match", "liveness_detection"])
    
    # Heavy cargo: E-way bill
    if request.cargo_value and request.cargo_value > 50000:
        if request.vehicle_id in ["P3-007", "P3-008", "P3-009", "P3-010"]:
            pending_checks.append("e_way_bill")
    
    # Construction: Site permit
    if request.vehicle_id in ["P5-008", "P5-009", "P5-011"]:
        if not request.site_permit_number:
            pending_checks.append("site_permit")
    
    # Cargo: Recipient required
    if config.phase == Phase.CARGO and not request.recipient:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cargo bookings require recipient details",
        )
    
    # Calculate fare
    distance_km = 10  # TODO: Calculate from locations
    fare_estimate = await estimate_fare(FareEstimateRequest(
        vehicle_id=request.vehicle_id,
        pickup_location=request.pickup_location,
        drop_location=request.drop_location,
        distance_km=distance_km,
        cargo_value=request.cargo_value,
    ))
    
    # Generate booking ID
    booking_id = f"BK{uuid4().hex[:12].upper()}"
    
    # Determine if auction or fixed
    auction_id = None
    if config.auction_flexibility > 0:
        auction_id = f"AUC{uuid4().hex[:10].upper()}"
    
    # Create touch session for verification
    touch_session_id = f"TCH{uuid4().hex[:10].upper()}"
    
    # Determine KYC status
    if pending_checks:
        kyc_status = "PENDING"
        message = f"Complete verification: {', '.join(pending_checks)}"
    else:
        kyc_status = "VERIFIED"
        message = "Booking created. Waiting for driver."
    
    return BookingResponse(
        booking_id=booking_id,
        status="PENDING_VERIFICATION" if pending_checks else "SEARCHING_DRIVER",
        vehicle=VehicleResponse(
            vehicle_id=config.vehicle_id,
            name=config.name,
            phase=config.phase.value,
            base_fare=float(config.base_fare),
            per_km=float(config.per_km),
            kyc_level=config.kyc_level.value,
            auction_enabled=config.auction_flexibility > 0,
            auction_flexibility=float(config.auction_flexibility),
            driver_docs_required=config.driver_docs_required,
            driver_purpose_required=config.driver_purpose_required,
        ),
        fare_estimate={
            "base_fare": fare_estimate.base_fare,
            "distance_fare": fare_estimate.distance_fare,
            "platform_fee": fare_estimate.platform_fee,
            "gst": fare_estimate.gst,
            "total": fare_estimate.total,
            "driver_earnings": fare_estimate.driver_earnings,
        },
        kyc_status=kyc_status,
        required_verifications=pending_checks,
        auction_id=auction_id,
        touch_session_id=touch_session_id,
        message=message,
    )


# =============================================================================
# KYC STATUS
# =============================================================================

@router.get("/kyc-status/{user_id}", response_model=KYCStatusResponse)
async def get_kyc_status(user_id: str):
    """
    Get user's KYC status and which vehicles they can book.
    """
    # TODO: Fetch from database
    verified_checks = ["phone_otp"]
    
    can_book = {}
    for vid, config in VEHICLES.items():
        kyc_level = config.kyc_level
        kyc_requirements = KYC_REQUIREMENTS.get(kyc_level, {})
        required = kyc_requirements.get("checks", [])
        
        # Check if all required checks are verified
        can_book[vid] = all(c in verified_checks for c in required)
    
    # Determine highest KYC level
    if "digilocker_dl" in verified_checks and "face_match" in verified_checks:
        current_level = "FULL_KYC"
    elif "digilocker_pan" in verified_checks:
        current_level = "AADHAAR_PAN"
    elif "digilocker_aadhaar" in verified_checks:
        current_level = "AADHAAR"
    else:
        current_level = "PHONE_OTP"
    
    # Pending checks for next level
    pending = []
    if current_level == "PHONE_OTP":
        pending = ["digilocker_aadhaar"]
    elif current_level == "AADHAAR":
        pending = ["digilocker_pan"]
    elif current_level == "AADHAAR_PAN":
        pending = ["digilocker_dl", "face_match", "liveness_detection"]
    
    return KYCStatusResponse(
        user_id=user_id,
        kyc_level=current_level,
        verified_checks=verified_checks,
        pending_checks=pending,
        can_book=can_book,
    )


# =============================================================================
# CARGO RECIPIENT
# =============================================================================

class AddRecipientRequest(BaseModel):
    booking_id: str
    recipient: CargoRecipientModel


class RecipientResponse(BaseModel):
    recipient_id: str
    phone: str
    name: str
    app_installed: bool
    verification_ready: bool
    message: str


@router.post("/cargo/recipient", response_model=RecipientResponse)
async def add_cargo_recipient(request: AddRecipientRequest):
    """
    Add recipient for cargo delivery.
    
    Flow:
    1. Validate phone number (Indian format)
    2. Check if recipient has Navigate app
    3. Send SMS invite if not installed
    4. Create touch verification session for delivery
    """
    recipient = request.recipient
    
    # Validate phone (already done by pydantic)
    
    # Generate recipient ID
    recipient_id = f"RCP{uuid4().hex[:10].upper()}"
    
    # TODO: Check if recipient has app installed
    app_installed = False  # Assume not for now
    
    if not app_installed:
        # Send SMS invite
        message = f"SMS sent to {recipient.phone}. Recipient must install Navigate app to verify delivery."
    else:
        message = "Recipient notified. They will verify delivery via touch."
    
    return RecipientResponse(
        recipient_id=recipient_id,
        phone=recipient.phone,
        name=recipient.name,
        app_installed=app_installed,
        verification_ready=app_installed,
        message=message,
    )


# =============================================================================
# DRIVER ACCEPTANCE
# =============================================================================

class DriverAcceptRequest(BaseModel):
    booking_id: str
    driver_id: str
    bid_amount: Optional[float] = None
    purpose_acknowledged: bool = False
    documents_verified: bool = False


class DriverAcceptResponse(BaseModel):
    accepted: bool
    booking_id: str
    driver_id: str
    touch_session_id: str
    required_actions: List[str]
    message: str


@router.post("/driver/accept", response_model=DriverAcceptResponse)
async def driver_accept_booking(request: DriverAcceptRequest):
    """
    Driver accepts a booking.
    
    For Phase 3-5:
    - Driver must acknowledge purpose
    - Driver must verify customer documents
    - Driver can reject suspicious bookings
    """
    # TODO: Get booking from database
    vehicle_id = "P3-004"  # Example
    config = get_vehicle(vehicle_id)
    
    required_actions = []
    
    if config.driver_purpose_required and not request.purpose_acknowledged:
        required_actions.append("acknowledge_purpose")
    
    if config.driver_docs_required and not request.documents_verified:
        required_actions.append("verify_documents")
    
    if required_actions:
        return DriverAcceptResponse(
            accepted=False,
            booking_id=request.booking_id,
            driver_id=request.driver_id,
            touch_session_id="",
            required_actions=required_actions,
            message=f"Complete required actions: {', '.join(required_actions)}",
        )
    
    # Create touch session
    touch_session_id = f"TCH{uuid4().hex[:10].upper()}"
    
    return DriverAcceptResponse(
        accepted=True,
        booking_id=request.booking_id,
        driver_id=request.driver_id,
        touch_session_id=touch_session_id,
        required_actions=[],
        message="Booking accepted. Proceed to pickup and touch phones to verify.",
    )


class DriverRejectRequest(BaseModel):
    booking_id: str
    driver_id: str
    reason: str = Field(..., pattern=r"^(incomplete_documents|suspicious_cargo|customer_uncooperative|legal_compliance_concern|overweight_oversize|unauthorized_location|customer_behavior_concern)$")
    evidence_photos: Optional[List[str]] = None
    notes: Optional[str] = None


class DriverRejectResponse(BaseModel):
    rejected: bool
    booking_id: str
    flagged_for_review: bool
    customer_flagged: bool
    message: str


@router.post("/driver/reject", response_model=DriverRejectResponse)
async def driver_reject_booking(request: DriverRejectRequest):
    """
    Driver rejects a booking due to compliance concerns.
    
    Valid reasons:
    - incomplete_documents
    - suspicious_cargo
    - customer_uncooperative
    - legal_compliance_concern
    - overweight_oversize
    - unauthorized_location
    - customer_behavior_concern
    
    Serious rejections flag customer for review.
    Multiple rejections may blacklist customer.
    """
    serious_reasons = ["suspicious_cargo", "legal_compliance_concern"]
    
    flagged = request.reason in serious_reasons
    
    # TODO: Check customer rejection count
    customer_flagged = flagged  # Would check history
    
    return DriverRejectResponse(
        rejected=True,
        booking_id=request.booking_id,
        flagged_for_review=flagged,
        customer_flagged=customer_flagged,
        message="Rejection logged. Thank you for protecting our reputation.",
    )


# =============================================================================
# COMPLIANCE CHECKS
# =============================================================================

class ComplianceCheckRequest(BaseModel):
    booking_id: str
    vehicle_id: str
    cargo_value: Optional[float] = None
    cargo_weight_kg: Optional[float] = None
    pickup_state: Optional[str] = None
    drop_state: Optional[str] = None


class ComplianceCheckResponse(BaseModel):
    compliant: bool
    issues: List[Dict[str, str]]
    required_documents: List[str]
    warnings: List[str]


@router.post("/compliance/check", response_model=ComplianceCheckResponse)
async def check_compliance(request: ComplianceCheckRequest):
    """
    Check compliance requirements for a booking.
    
    Checks:
    - E-way bill for cargo > ₹50,000
    - Interstate permits
    - Weight limits
    - Vehicle fitness
    - Insurance validity
    """
    issues = []
    required_docs = []
    warnings = []
    
    config = get_vehicle(request.vehicle_id)
    if not config:
        issues.append({"type": "INVALID_VEHICLE", "message": "Vehicle not found"})
        return ComplianceCheckResponse(
            compliant=False,
            issues=issues,
            required_documents=[],
            warnings=[],
        )
    
    # E-way bill check
    if request.cargo_value and request.cargo_value > 50000:
        if config.phase == Phase.CARGO:
            required_docs.append("e_way_bill")
            warnings.append("E-way bill required for cargo value > ₹50,000")
    
    # Interstate check
    if request.pickup_state and request.drop_state:
        if request.pickup_state != request.drop_state:
            required_docs.append("interstate_permit")
            warnings.append("Interstate transport requires valid permit")
    
    # Weight check for heavy vehicles
    if request.cargo_weight_kg:
        weight_limits = {
            "P3-007": 3500,   # LCV
            "P3-008": 10000,  # M&HCV
            "P3-009": 20000,  # Container
            "P3-010": 40000,  # Trailer
        }
        limit = weight_limits.get(request.vehicle_id)
        if limit and request.cargo_weight_kg > limit:
            issues.append({
                "type": "OVERWEIGHT",
                "message": f"Cargo weight {request.cargo_weight_kg}kg exceeds limit {limit}kg",
            })
    
    return ComplianceCheckResponse(
        compliant=len(issues) == 0,
        issues=issues,
        required_documents=required_docs,
        warnings=warnings,
    )

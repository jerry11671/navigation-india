"""
Registration Driver Agent - Multi-stage state machine onboarding.

This agent:
- Manages driver registration with state machine
- Handles partial saves for multi-stage onboarding
- Validates Indian compliance documents
"""

import asyncio
import json
import os
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel, Field, field_validator, model_validator

from domain.interfaces import IRepository, IStorageAdapter, ILogger, IOTPService
from domain.registration_entities import (
    Driver, DriverStatus, Document, DocumentType
)
from domain.badge_entities import (
    DriverComplianceStatusResponse, DriverComplianceStatus, DocumentExpiryWarning
)
from shared.factory import ServiceFactory
from shared.openapi_config import get_openapi_config
from shared.badge_generator import BadgeGenerator
from shared.document_expiry import get_document_expiry_warnings
from shared.redis_client import get_redis


# ============================================================================
# Pydantic Models for Document Uploads
# ============================================================================

class IdentityDocumentUpload(BaseModel):
    """Identity document upload model."""
    driver_id: str
    pan_number: Optional[str] = None
    aadhaar_number: Optional[str] = None
    epic_number: Optional[str] = None  # Fallback
    family_reference_1_name: Optional[str] = None
    family_reference_1_phone: Optional[str] = None
    family_reference_2_name: Optional[str] = None
    family_reference_2_phone: Optional[str] = None


class LicenseDocumentUpload(BaseModel):
    """License document upload model."""
    driver_id: str
    license_number: str
    license_issue_date: str  # ISO format
    experience_years: int = Field(..., ge=2, description="Must have 2+ years experience")


class VehicleDocumentUpload(BaseModel):
    """Vehicle document upload model."""
    driver_id: str
    rc_number: str
    plate_type: str = Field(..., description="Must be COMMERCIAL_YELLOW")
    fitness_expiry: str  # ISO format
    puc_expiry: str  # ISO format
    
    @field_validator('plate_type')
    @classmethod
    def validate_plate_type(cls, v, info):
        """Validate commercial yellow plate."""
        if v.upper() != "COMMERCIAL_YELLOW":
            raise ValueError("Vehicle must have commercial yellow plate")
        return v.upper()


class VehiclePhotoUpload(BaseModel):
    """Vehicle photo upload model."""
    driver_id: str
    photo_angle: str = Field(..., description="FRONT, BACK, LEFT, or RIGHT")


class SafetyVerificationUpload(BaseModel):
    """Safety verification upload model."""
    driver_id: str
    panic_button_installed: bool
    verification_photo_path: Optional[str] = None


# ============================================================================
# State Machine Logic
# ============================================================================

def validate_driver_completeness(driver: Driver) -> tuple[bool, list[str]]:
    """
    Validate if driver has all mandatory documents.
    
    Returns:
        Tuple of (is_complete, missing_items)
    """
    missing = []
    
    # Identity: PAN or Aadhaar/EPIC
    if not driver.pan_card:
        missing.append("PAN Card")
    if not driver.aadhaar and not driver.epic_card:
        missing.append("Aadhaar or EPIC Card")
    if not driver.family_reference_1:
        missing.append("Family Reference 1")
    if not driver.family_reference_2:
        missing.append("Family Reference 2")
    
    # License
    if not driver.commercial_license:
        missing.append("Commercial Driving License")
    if not driver.license_experience_years or driver.license_experience_years < 2:
        missing.append("License with 2+ years experience")
    
    # Vehicle
    if not driver.registration_certificate:
        missing.append("Registration Certificate")
    if driver.vehicle_plate_type != "COMMERCIAL_YELLOW":
        missing.append("Commercial Yellow Plate")
    if not driver.fitness_certificate:
        missing.append("Fitness Certificate")
    if not driver.puc:
        missing.append("PUC Certificate")
    
    # Vehicle photos (4 angles)
    if not driver.vehicle_photo_front:
        missing.append("Vehicle Photo - Front")
    if not driver.vehicle_photo_back:
        missing.append("Vehicle Photo - Back")
    if not driver.vehicle_photo_left:
        missing.append("Vehicle Photo - Left")
    if not driver.vehicle_photo_right:
        missing.append("Vehicle Photo - Right")
    
    # Safety
    if not driver.panic_button_verified:
        missing.append("Panic/SOS Button Verification")
    
    return len(missing) == 0, missing


def update_driver_status(driver: Driver) -> Driver:
    """
    Update driver status based on completeness.
    
    State machine: INCOMPLETE -> PENDING_VERIFICATION -> ACTIVE
    """
    is_complete, missing = validate_driver_completeness(driver)
    
    if not is_complete:
        driver.status = DriverStatus.INCOMPLETE
    elif driver.status == DriverStatus.INCOMPLETE:
        # All documents uploaded, move to verification
        driver.status = DriverStatus.PENDING_VERIFICATION
    # ACTIVE status is set by compliance-audit after verification
    
    return driver


# ============================================================================
# Application State
# ============================================================================

class DriverRegistrationState:
    """Application state for Driver Registration agent."""
    
    def __init__(self, repo: IRepository, storage: IStorageAdapter, logger: ILogger):
        """
        Initialize state with dependencies.
        
        Args:
            repo: Repository adapter
            storage: Storage adapter for file uploads
            logger: Logger adapter
        """
        self.repo = repo
        self.storage = storage
        self.logger = logger


state: Optional[DriverRegistrationState] = None


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager with dependency injection."""
    global state
    
    service_name = os.getenv("SERVICE_NAME", "registration-driver")
    deps = ServiceFactory.create_all_dependencies(service_name)
    
    state = DriverRegistrationState(
        repo=deps["repo"],
        storage=deps["storage"],
        logger=deps["logger"]
    )
    
    state.logger.info("Registration Driver agent starting up...")
    
    if not state.repo.ping():
        raise ConnectionError("Repository connection failed")
    
    state.logger.info("Registration Driver agent online")
    
    yield
    
    state.logger.info("Registration Driver agent offline")


openapi_config = get_openapi_config(
    title="Registration Driver Agent API",
    version="1.0.0",
    description="""
    ## Registration Driver Agent - Multi-Stage Onboarding
    
    This agent handles driver registration with a state machine-based onboarding process.
    
    ### Key Features:
    - **State Machine**: INCOMPLETE → PENDING_VERIFICATION → ACTIVE → SUSPENDED
    - **Partial Saves**: Frontend can send data from different screens independently
    - **Indian Compliance**: Validates all mandatory documents
    - **Commercial Yellow Plate**: Enforced for vehicle registration
    
    ### Business Logic:
    - **Multi-Stage Onboarding**: 
      - Identity documents (PAN, Aadhaar, 2 family references)
      - License (CDL with 2+ years experience)
      - Vehicle documents (RC, Fitness, PUC - all must be commercial)
      - Vehicle condition photos (4 angles required)
      - Safety verification (Panic/SOS button)
    - **Partial Save Support**: 
      - Each upload endpoint supports partial saves
      - Status automatically updates based on completeness
      - Frontend can send data from different screens independently
    - **Status Transitions**: 
      - INCOMPLETE: Missing mandatory documents
      - PENDING_VERIFICATION: All documents uploaded, awaiting verification
      - ACTIVE: Verified and approved (set by compliance-audit)
      - SUSPENDED: Compliance violation or document expiry
    
    ### Workflow:
    1. **Driver Registration**: 
       - `POST /register` creates driver profile
       - Status: INCOMPLETE
    2. **Document Uploads** (can be done in any order): 
       - `POST /identity/upload` - Identity documents
       - `POST /license/upload` - Commercial license
       - `POST /vehicle/upload` - Vehicle documents
       - `POST /vehicle/photos/upload` - Condition photos (4 angles)
       - `POST /safety/verify` - Panic button verification
    3. **Status Update**: 
       - System automatically moves to PENDING_VERIFICATION when complete
       - Compliance-audit verifies and activates
    """,
    agent_name="registration-driver"
)

app = FastAPI(
    **openapi_config,
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="registration-driver")
app.add_middleware(MetricsMiddleware, agent_name="registration-driver")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register_driver(
    phone_number: str = Form(...),
    email: Optional[str] = Form(None),
    name: Optional[str] = Form(...)
) -> Dict[str, Any]:
    """
    Register a new driver.
    
    Args:
        phone_number: Driver phone number
        email: Driver email
        name: Driver name
        
    Returns:
        Created driver
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    # Check if driver already exists
    existing = state.repo.get_driver_by_phone(phone_number)
    if existing:
        return {
            "driver_id": existing.driver_id,
            "status": existing.status.value,
            "message": "Driver already registered"
        }
    
    # Create new driver
    driver = Driver(
        driver_id=str(uuid.uuid4()),
        phone_number=phone_number,
        email=email,
        name=name,
        status=DriverStatus.INCOMPLETE
    )
    
    state.repo.save_driver(driver)
    state.logger.info(f"Driver registered: {driver.driver_id}")
    
    return {
        "driver_id": driver.driver_id,
        "status": driver.status.value,
        "message": "Driver registered successfully. Please upload documents."
    }


@app.post("/identity/upload", status_code=status.HTTP_200_OK)
async def upload_identity_documents(
    driver_id: str = Form(...),
    pan_file: Optional[UploadFile] = File(None),
    pan_number: Optional[str] = Form(None),
    aadhaar_file: Optional[UploadFile] = File(None),
    aadhaar_number: Optional[str] = Form(None),
    epic_file: Optional[UploadFile] = File(None),
    epic_number: Optional[str] = Form(None),
    family_ref1_file: Optional[UploadFile] = File(None),
    family_ref1_name: Optional[str] = Form(None),
    family_ref1_phone: Optional[str] = Form(None),
    family_ref2_file: Optional[UploadFile] = File(None),
    family_ref2_name: Optional[str] = Form(None),
    family_ref2_phone: Optional[str] = Form(None)
) -> Dict[str, Any]:
    """
    Upload identity documents (partial save supported).
    
    Args:
        driver_id: Driver ID
        pan_file, pan_number: PAN card
        aadhaar_file, aadhaar_number: Aadhaar card
        epic_file, epic_number: EPIC card (fallback)
        family_ref1/2: Family references
        
    Returns:
        Upload result
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    driver = state.repo.get_driver(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    # Save PAN card
    if pan_file and pan_number:
        file_content = await pan_file.read()
        file_path = f"drivers/{driver_id}/identity/pan_{datetime.utcnow().timestamp()}.pdf"
        state.storage.save_file(file_path, file_content)
        driver.pan_card = Document(
            document_type=DocumentType.PAN_CARD,
            document_id=pan_number,
            file_path=file_path
        )
    
    # Save Aadhaar
    if aadhaar_file and aadhaar_number:
        file_content = await aadhaar_file.read()
        file_path = f"drivers/{driver_id}/identity/aadhaar_{datetime.utcnow().timestamp()}.pdf"
        state.storage.save_file(file_path, file_content)
        driver.aadhaar = Document(
            document_type=DocumentType.AADHAAR,
            document_id=aadhaar_number,
            file_path=file_path
        )
    
    # Save EPIC (fallback)
    if epic_file and epic_number:
        file_content = await epic_file.read()
        file_path = f"drivers/{driver_id}/identity/epic_{datetime.utcnow().timestamp()}.pdf"
        state.storage.save_file(file_path, file_content)
        driver.epic_card = Document(
            document_type=DocumentType.EPIC_CARD,
            document_id=epic_number,
            file_path=file_path
        )
    
    # Save family references
    if family_ref1_file and family_ref1_name and family_ref1_phone:
        file_content = await family_ref1_file.read()
        file_path = f"drivers/{driver_id}/identity/family_ref1_{datetime.utcnow().timestamp()}.pdf"
        state.storage.save_file(file_path, file_content)
        driver.family_reference_1 = Document(
            document_type=DocumentType.FAMILY_REFERENCE_1,
            document_id=f"{family_ref1_name}_{family_ref1_phone}",
            file_path=file_path,
            metadata={"name": family_ref1_name, "phone": family_ref1_phone}
        )
    
    if family_ref2_file and family_ref2_name and family_ref2_phone:
        file_content = await family_ref2_file.read()
        file_path = f"drivers/{driver_id}/identity/family_ref2_{datetime.utcnow().timestamp()}.pdf"
        state.storage.save_file(file_path, file_content)
        driver.family_reference_2 = Document(
            document_type=DocumentType.FAMILY_REFERENCE_2,
            document_id=f"{family_ref2_name}_{family_ref2_phone}",
            file_path=file_path,
            metadata={"name": family_ref2_name, "phone": family_ref2_phone}
        )
    
    # Update status and save (partial save)
    driver = update_driver_status(driver)
    driver.updated_at = datetime.utcnow().isoformat()
    state.repo.save_driver(driver)
    
    state.logger.info(f"Identity documents uploaded for driver {driver_id}")
    
    return {
        "success": True,
        "driver_id": driver_id,
        "status": driver.status.value,
        "message": "Identity documents saved (partial save supported)"
    }


@app.post("/license/upload", status_code=status.HTTP_200_OK)
async def upload_license_document(
    driver_id: str = Form(...),
    license_file: UploadFile = File(...),
    license_number: str = Form(...),
    license_issue_date: str = Form(...),
    experience_years: int = Form(..., ge=2)
) -> Dict[str, Any]:
    """
    Upload commercial driving license.
    
    Args:
        driver_id: Driver ID
        license_file: License document
        license_number: License number
        license_issue_date: Issue date (ISO format)
        experience_years: Years of experience (must be 2+)
        
    Returns:
        Upload result
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    driver = state.repo.get_driver(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    # Save license file
    file_content = await license_file.read()
    file_path = f"drivers/{driver_id}/license/cdl_{datetime.utcnow().timestamp()}.pdf"
    state.storage.save_file(file_path, file_content)
    
    # Create license document
    driver.commercial_license = Document(
        document_type=DocumentType.COMMERCIAL_DRIVING_LICENSE,
        document_id=license_number,
        file_path=file_path,
        issue_date=license_issue_date
    )
    driver.license_experience_years = experience_years
    
    # Update status and save (partial save)
    driver = update_driver_status(driver)
    driver.updated_at = datetime.utcnow().isoformat()
    state.repo.save_driver(driver)
    
    state.logger.info(f"License uploaded for driver {driver_id}")
    
    return {
        "success": True,
        "driver_id": driver_id,
        "status": driver.status.value,
        "message": "License document saved"
    }


@app.post("/vehicle/upload", status_code=status.HTTP_200_OK)
async def upload_vehicle_documents(
    driver_id: str = Form(...),
    rc_file: UploadFile = File(...),
    rc_number: str = Form(...),
    plate_type: str = Form(...),
    fitness_file: UploadFile = File(...),
    fitness_expiry: str = Form(...),
    puc_file: UploadFile = File(...),
    puc_expiry: str = Form(...)
) -> Dict[str, Any]:
    """
    Upload vehicle documents (RC, Fitness, PUC).
    
    Args:
        driver_id: Driver ID
        rc_file, rc_number: Registration Certificate
        plate_type: Must be COMMERCIAL_YELLOW
        fitness_file, fitness_expiry: Fitness Certificate
        puc_file, puc_expiry: PUC Certificate
        
    Returns:
        Upload result
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    if plate_type.upper() != "COMMERCIAL_YELLOW":
        raise HTTPException(
            status_code=400,
            detail="Vehicle must have commercial yellow plate"
        )
    
    driver = state.repo.get_driver(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    # Save RC
    rc_content = await rc_file.read()
    rc_path = f"drivers/{driver_id}/vehicle/rc_{datetime.utcnow().timestamp()}.pdf"
    state.storage.save_file(rc_path, rc_content)
    driver.registration_certificate = Document(
        document_type=DocumentType.REGISTRATION_CERTIFICATE,
        document_id=rc_number,
        file_path=rc_path
    )
    driver.vehicle_plate_type = "COMMERCIAL_YELLOW"
    
    # Save Fitness
    fitness_content = await fitness_file.read()
    fitness_path = f"drivers/{driver_id}/vehicle/fitness_{datetime.utcnow().timestamp()}.pdf"
    state.storage.save_file(fitness_path, fitness_content)
    driver.fitness_certificate = Document(
        document_type=DocumentType.FITNESS_CERTIFICATE,
        document_id=rc_number,  # Linked to RC
        file_path=fitness_path,
        expiry_date=fitness_expiry
    )
    
    # Save PUC
    puc_content = await puc_file.read()
    puc_path = f"drivers/{driver_id}/vehicle/puc_{datetime.utcnow().timestamp()}.pdf"
    state.storage.save_file(puc_path, puc_content)
    driver.puc = Document(
        document_type=DocumentType.PUC,
        document_id=rc_number,  # Linked to RC
        file_path=puc_path,
        expiry_date=puc_expiry
    )
    
    # Update status and save (partial save)
    driver = update_driver_status(driver)
    driver.updated_at = datetime.utcnow().isoformat()
    state.repo.save_driver(driver)
    
    state.logger.info(f"Vehicle documents uploaded for driver {driver_id}")
    
    return {
        "success": True,
        "driver_id": driver_id,
        "status": driver.status.value,
        "message": "Vehicle documents saved"
    }


@app.post("/vehicle/photos/upload", status_code=status.HTTP_200_OK)
async def upload_vehicle_photo(
    driver_id: str = Form(...),
    photo_angle: str = Form(..., description="FRONT, BACK, LEFT, or RIGHT"),
    photo_file: UploadFile = File(...)
) -> Dict[str, Any]:
    """
    Upload vehicle condition photo (4 angles required).
    
    Args:
        driver_id: Driver ID
        photo_angle: FRONT, BACK, LEFT, or RIGHT
        photo_file: Photo file
        
    Returns:
        Upload result
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    photo_angle = photo_angle.upper()
    if photo_angle not in ["FRONT", "BACK", "LEFT", "RIGHT"]:
        raise HTTPException(status_code=400, detail="Invalid photo angle")
    
    driver = state.repo.get_driver(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    # Save photo
    photo_content = await photo_file.read()
    photo_path = f"drivers/{driver_id}/vehicle/photos/{photo_angle.lower()}_{datetime.utcnow().timestamp()}.jpg"
    state.storage.save_file(photo_path, photo_content)
    
    # Map angle to document type
    doc_type_map = {
        "FRONT": DocumentType.VEHICLE_PHOTO_FRONT,
        "BACK": DocumentType.VEHICLE_PHOTO_BACK,
        "LEFT": DocumentType.VEHICLE_PHOTO_LEFT,
        "RIGHT": DocumentType.VEHICLE_PHOTO_RIGHT
    }
    
    doc = Document(
        document_type=doc_type_map[photo_angle],
        document_id=f"{driver_id}_{photo_angle}",
        file_path=photo_path
    )
    
    # Set appropriate photo field
    if photo_angle == "FRONT":
        driver.vehicle_photo_front = doc
    elif photo_angle == "BACK":
        driver.vehicle_photo_back = doc
    elif photo_angle == "LEFT":
        driver.vehicle_photo_left = doc
    elif photo_angle == "RIGHT":
        driver.vehicle_photo_right = doc
    
    # Update status and save (partial save)
    driver = update_driver_status(driver)
    driver.updated_at = datetime.utcnow().isoformat()
    state.repo.save_driver(driver)
    
    state.logger.info(f"Vehicle photo uploaded for driver {driver_id}: {photo_angle}")
    
    return {
        "success": True,
        "driver_id": driver_id,
        "photo_angle": photo_angle,
        "status": driver.status.value,
        "message": f"Vehicle photo ({photo_angle}) saved"
    }


@app.post("/safety/verify", status_code=status.HTTP_200_OK)
async def verify_panic_button(
    driver_id: str = Form(...),
    panic_button_installed: bool = Form(...),
    verification_file: Optional[UploadFile] = File(None)
) -> Dict[str, Any]:
    """
    Verify panic/SOS button installation.
    
    Args:
        driver_id: Driver ID
        panic_button_installed: Whether button is installed
        verification_file: Optional verification photo
        
    Returns:
        Verification result
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    driver = state.repo.get_driver(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    driver.panic_button_verified = panic_button_installed
    
    if verification_file:
        file_content = await verification_file.read()
        file_path = f"drivers/{driver_id}/safety/panic_button_{datetime.utcnow().timestamp()}.jpg"
        state.storage.save_file(file_path, file_content)
        driver.panic_button_verification = Document(
            document_type=DocumentType.PANIC_BUTTON_VERIFICATION,
            document_id=f"{driver_id}_panic_button",
            file_path=file_path
        )
    
    # Update status and save (partial save)
    driver = update_driver_status(driver)
    driver.updated_at = datetime.utcnow().isoformat()
    state.repo.save_driver(driver)
    
    state.logger.info(f"Panic button verification for driver {driver_id}: {panic_button_installed}")
    
    return {
        "success": True,
        "driver_id": driver_id,
        "panic_button_verified": panic_button_installed,
        "status": driver.status.value,
        "message": "Panic button verification saved"
    }


@app.get("/driver/{driver_id}")
async def get_driver(driver_id: str) -> Dict[str, Any]:
    """Get driver registration status."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")

    cache_key = f"driver_profile:{driver_id}"
    try:
        redis = get_redis()
        cached = redis.get(cache_key)
        if cached:
            return json.loads(cached)
    except Exception:
        pass
    
    driver = state.repo.get_driver(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    is_complete, missing = validate_driver_completeness(driver)

    response_data = {
        "driver_id": driver.driver_id,
        "status": driver.status.value,
        "is_complete": is_complete,
        "missing_documents": missing,
        "phone_verified": driver.phone_verified
    }

    try:
        redis = get_redis()
        redis.setex(cache_key, 3600, json.dumps(response_data))
    except Exception:
        pass

    return response_data


@app.get(
    "/driver/{driver_id}/status",
    response_model=DriverComplianceStatusResponse,
    tags=["🚗 Driver Journey"],
    summary="Get driver compliance status with document expiry and badge validity",
    description="""
    ## Driver Compliance Status
    
    Returns comprehensive compliance status including:
    - Badge validity (1-year trust rule)
    - Document expiry dates and warnings (30 days, 7 days)
    - Blocked endpoints if suspended
    - Audit trail of badge generation
    
    ### Response Fields:
    - **compliance_status**: Overall compliance status (ACTIVE, SUSPENDED_COMPLIANCE, etc.)
    - **badge**: Badge information with issue_date and expiry_date
    - **documents**: All driver documents with expiry dates
    - **expiry_warnings**: Active warnings (30 days, 7 days)
    - **blocked_endpoints**: List of blocked endpoints if suspended
    - **action_required**: Action message for driver if blocked
    - **audit_trail**: Badge generation and verification history
    
    ### Warning Thresholds:
    - **30 Days Out**: Yellow "Document Expiring Soon" warning
    - **7 Days Out**: High-priority "Immediate Action Required" notification
    - **On Expiry**: Hard block - driver cannot bid or accept rides
    
    ### Example Response:
    ```json
    {
      "driver_id": "driver-123",
      "compliance_status": "ACTIVE",
      "badge": {
        "badge_id": "badge-abc-xyz",
        "issue_date": "2024-01-15T10:00:00Z",
        "expiry_date": "2025-01-15T10:00:00Z",
        "status": "ACTIVE"
      },
      "documents": [
        {
          "document_type": "LICENSE",
          "expiry_date": "2028-01-15T00:00:00Z",
          "status": "VALID"
        }
      ],
      "expiry_warnings": [],
      "blocked_endpoints": [],
      "action_required": null,
      "audit_trail": [
        {
          "event": "BADGE_GENERATED",
          "timestamp": "2024-01-15T10:00:00Z",
          "agent": "compliance-audit",
          "details": "All mandatory documents verified"
        }
      ]
    }
    ```
    """
)
async def get_driver_status(driver_id: str) -> DriverComplianceStatusResponse:
    """
    Get driver compliance status with document expiry and badge validity.
    
    Returns comprehensive compliance information including badge status,
    document expiry dates, warnings, and audit trail.
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    driver = state.repo.get_driver(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    # Initialize services
    badge_generator = BadgeGenerator(state.repo, state.logger)
    from shared.blocker_service import BlockerService
    blocker_service = BlockerService(state.repo, state.logger)
    
    # Get badge
    badge = badge_generator.check_badge_validity(driver_id)
    
    # Get all documents
    documents = state.repo.get_driver_documents(driver_id)
    
    # Get expiry warnings
    warnings_data = get_document_expiry_warnings(driver_id, state.repo, state.logger)
    expiry_warnings = [
        DocumentExpiryWarning(**w) for w in warnings_data
    ]
    
    # Check compliance status
    compliance_status = blocker_service.check_driver_status(driver_id)
    
    # Get blocked endpoints
    blocked_endpoints = blocker_service.get_blocked_endpoints(driver_id)
    
    # Get action required message
    is_blocked, action_required = blocker_service.is_blocked(driver_id, "/submit_bid")
    
    # Build audit trail
    audit_trail = []
    if badge:
        audit_trail.append({
            "event": "BADGE_GENERATED",
            "timestamp": badge.generated_at,
            "agent": badge.generated_by,
            "details": f"Badge generated with {len(badge.verified_documents)} verified documents"
        })
        audit_trail.append({
            "event": "BADGE_VERIFIED",
            "timestamp": badge.issue_date,
            "agent": badge.generated_by,
            "details": f"Badge verified and activated. Expires on {badge.expiry_date}"
        })
    
    # Add document verification events
    for doc in documents:
        if doc.verified_at:
            audit_trail.append({
                "event": "DOCUMENT_VERIFIED",
                "timestamp": doc.verified_at,
                "agent": doc.verified_by or "compliance-audit",
                "details": f"{doc.document_type.value} verified. Expires on {doc.expiry_date}"
            })
    
    # Sort audit trail by timestamp
    audit_trail.sort(key=lambda x: x.get("timestamp", ""))
    
    return DriverComplianceStatusResponse(
        driver_id=driver_id,
        compliance_status=compliance_status,
        badge=badge,
        documents=documents,
        expiry_warnings=expiry_warnings,
        blocked_endpoints=blocked_endpoints,
        action_required=action_required,
        audit_trail=audit_trail
    )


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    if not state:
        return {"status": "unhealthy", "service": "registration-driver"}
    
    try:
        repo_status = "connected" if state.repo.ping() else "disconnected"
    except:
        repo_status = "disconnected"
    
    return {
        "status": "healthy",
        "service": "registration-driver",
        "repository": repo_status
    }

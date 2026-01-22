"""
Registration Passenger Agent - Handles rider profiles, phone OTP verification, and basic KYC.

This agent:
- Manages passenger/rider registration
- Handles phone OTP verification
- Processes basic KYC document uploads
"""

import asyncio
import json
import os
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel, Field, field_validator, model_validator

from domain.interfaces import IRepository, IStorageAdapter, ILogger, IOTPService
from domain.registration_entities import Passenger, PassengerStatus, Document, DocumentType
from domain.premium_entities import IDVResult, Gender
from domain.subscription_entities import SubscriptionTier
from shared.factory import ServiceFactory
from shared.openapi_config import get_openapi_config
from shared.ocr_service import OCRService
from shared.subscription_service import SubscriptionService
from shared.redis_client import get_redis


# ============================================================================
# Pydantic Models
# ============================================================================

class OTPRequest(BaseModel):
    """OTP request model."""
    phone_number: str = Field(..., description="Phone number with country code")
    
    @field_validator('phone_number')
    @classmethod
    def validate_phone(cls, v, info):
        """Validate phone number format."""
        if not v.startswith('+'):
            raise ValueError("Phone number must include country code (e.g., +91)")
        return v


class OTPVerify(BaseModel):
    """OTP verification model."""
    phone_number: str = Field(..., description="Phone number")
    otp_id: str = Field(..., description="OTP ID from send_otp response")
    otp_code: str = Field(..., description="6-digit OTP code")
    
    @field_validator('otp_code')
    @classmethod
    def validate_otp(cls, v, info):
        """Validate OTP format."""
        if not v.isdigit() or len(v) != 6:
            raise ValueError("OTP must be 6 digits")
        return v


class PassengerCreate(BaseModel):
    """Passenger creation model."""
    phone_number: str = Field(..., description="Phone number")
    email: Optional[str] = Field(None, description="Email address")
    name: Optional[str] = Field(None, description="Full name")


class PassengerResponse(BaseModel):
    """Passenger response model."""
    passenger_id: str
    phone_number: str
    email: Optional[str]
    name: Optional[str]
    status: str
    phone_verified: bool
    kyc_complete: bool


# ============================================================================
# Application State
# ============================================================================

class RegistrationState:
    """Application state for Registration Passenger agent."""
    
    def __init__(self, repo: IRepository, storage: IStorageAdapter, logger: ILogger, otp_service: Optional[IOTPService]):
        """
        Initialize state with dependencies.
        
        Args:
            repo: Repository adapter
            storage: Storage adapter for file uploads
            logger: Logger adapter
            otp_service: OTP service adapter (optional)
        """
        self.repo = repo
        self.storage = storage
        self.logger = logger
        self.otp_service = otp_service
        self.otp_store: Dict[str, Dict[str, Any]] = {}  # In-memory OTP store
        self.ocr_service = OCRService(storage, logger)
        self.subscription_service = SubscriptionService(repo, logger)


state: Optional[RegistrationState] = None


# ============================================================================
# OTP Service (Simple Implementation)
# ============================================================================

class SimpleOTPService(IOTPService):
    """Simple in-memory OTP service for development."""
    
    def __init__(self, logger: ILogger):
        self.logger = logger
        self.otps: Dict[str, Dict[str, Any]] = {}
    
    def send_otp(self, phone_number: str) -> str:
        """Send OTP (generates random 6-digit code)."""
        import random
        otp_code = str(random.randint(100000, 999999))
        otp_id = str(uuid.uuid4())
        
        self.otps[otp_id] = {
            "phone_number": phone_number,
            "otp_code": otp_code,
            "created_at": datetime.utcnow().isoformat(),
            "verified": False
        }
        
        # In production, send SMS via Twilio/AWS SNS
        self.logger.info(f"OTP {otp_code} sent to {phone_number} (OTP ID: {otp_id})")
        
        return otp_id
    
    def verify_otp(self, otp_id: str, otp_code: str) -> bool:
        """Verify OTP code."""
        if otp_id not in self.otps:
            return False
        
        otp_data = self.otps[otp_id]
        
        # Check if already verified
        if otp_data["verified"]:
            return False
        
        # Check if expired (5 minutes)
        created_at = datetime.fromisoformat(otp_data["created_at"])
        if (datetime.utcnow() - created_at).total_seconds() > 300:
            return False
        
        # Verify code
        if otp_data["otp_code"] == otp_code:
            otp_data["verified"] = True
            return True
        
        return False


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager with dependency injection."""
    global state
    
    service_name = os.getenv("SERVICE_NAME", "registration-passenger")
    deps = ServiceFactory.create_all_dependencies(service_name)
    
    # Create simple OTP service (can be replaced with Twilio adapter later)
    otp_service = SimpleOTPService(deps["logger"])
    
    state = RegistrationState(
        repo=deps["repo"],
        storage=deps["storage"],
        logger=deps["logger"],
        otp_service=otp_service
    )
    
    state.logger.info("Registration Passenger agent starting up...")
    
    if not state.repo.ping():
        raise ConnectionError("Repository connection failed")
    
    state.logger.info("Registration Passenger agent online")
    
    yield
    
    state.logger.info("Registration Passenger agent offline")


openapi_config = get_openapi_config(
    title="Registration Passenger Agent API",
    version="1.0.0",
    description="""
    ## Registration Passenger Agent - Rider Registration and KYC
    
    This agent handles passenger/rider registration with phone OTP verification and basic KYC.
    
    ### Key Features:
    - **Phone OTP Verification**: 6-digit code sent via SMS (development: in-memory, production: Twilio/AWS SNS)
    - **Basic KYC**: Document upload for identity verification
    - **Status Flow**: UNVERIFIED → VERIFIED → KYC_PENDING → KYC_COMPLETE
    
    ### Business Logic:
    - **OTP Flow**: 
      1. `POST /otp/send` - Sends 6-digit OTP to phone number
      2. `POST /otp/verify` - Verifies OTP code (5-minute expiry)
      3. Phone marked as verified, status updated to VERIFIED
    - **KYC Process**: 
      - Upload identity document (PAN or Aadhaar)
      - System marks KYC as complete when document uploaded
      - Status updated to KYC_COMPLETE
    
    ### Workflow:
    1. **Registration**: 
       - `POST /register` creates passenger profile
       - Status: UNVERIFIED
    2. **Phone Verification**: 
       - `POST /otp/send` - Sends OTP
       - `POST /otp/verify` - Verifies OTP
       - Status: VERIFIED
    3. **KYC Upload**: 
       - `POST /kyc/upload` - Uploads identity document
       - Status: KYC_COMPLETE
    """,
    agent_name="registration-passenger"
)

app = FastAPI(
    **openapi_config,
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="registration-passenger")
app.add_middleware(MetricsMiddleware, agent_name="registration-passenger")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/otp/send", status_code=status.HTTP_200_OK)
async def send_otp(request: OTPRequest) -> Dict[str, Any]:
    """
    Send OTP to phone number.
    
    Args:
        request: OTP request with phone number
        
    Returns:
        OTP ID for verification
    """
    if not state or not state.otp_service:
        raise HTTPException(status_code=500, detail="OTP service not available")
    
    otp_id = state.otp_service.send_otp(request.phone_number)
    
    return {
        "otp_id": otp_id,
        "message": "OTP sent successfully",
        "phone_number": request.phone_number
    }


@app.post("/otp/verify", status_code=status.HTTP_200_OK)
async def verify_otp(request: OTPVerify) -> Dict[str, Any]:
    """
    Verify OTP code.
    
    Args:
        request: OTP verification request
        
    Returns:
        Verification result
    """
    if not state or not state.otp_service:
        raise HTTPException(status_code=500, detail="OTP service not available")
    
    verified = state.otp_service.verify_otp(request.otp_id, request.otp_code)
    
    if not verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP"
        )
    
    # Update passenger phone verification status
    passenger = state.repo.get_passenger_by_phone(request.phone_number)
    if passenger:
        passenger.phone_verified = True
        passenger.otp_verified_at = datetime.utcnow().isoformat()
        passenger.status = PassengerStatus.VERIFIED
        state.repo.save_passenger(passenger)
    
    return {
        "verified": True,
        "message": "Phone number verified successfully"
    }


@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register_passenger(passenger_data: PassengerCreate) -> PassengerResponse:
    """
    Register a new passenger.
    
    Args:
        passenger_data: Passenger registration data
        
    Returns:
        Created passenger
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    # Check if passenger already exists
    existing = state.repo.get_passenger_by_phone(passenger_data.phone_number)
    if existing:
        return PassengerResponse(
            passenger_id=existing.passenger_id,
            phone_number=existing.phone_number,
            email=existing.email,
            name=existing.name,
            status=existing.status.value,
            phone_verified=existing.phone_verified,
            kyc_complete=existing.kyc_complete
        )
    
    # Create new passenger
    passenger = Passenger(
        passenger_id=str(uuid.uuid4()),
        phone_number=passenger_data.phone_number,
        email=passenger_data.email,
        name=passenger_data.name,
        status=PassengerStatus.UNVERIFIED
    )
    
    state.repo.save_passenger(passenger)
    state.logger.info(f"Passenger registered: {passenger.passenger_id}")
    
    return PassengerResponse(
        passenger_id=passenger.passenger_id,
        phone_number=passenger.phone_number,
        email=passenger.email,
        name=passenger.name,
        status=passenger.status.value,
        phone_verified=passenger.phone_verified,
        kyc_complete=passenger.kyc_complete
    )


@app.post("/kyc/upload", status_code=status.HTTP_200_OK)
async def upload_kyc_document(
    passenger_id: str = Form(...),
    document_type: str = Form(...),
    document_id: str = Form(...),
    file: UploadFile = File(...)
) -> Dict[str, Any]:
    """
    Upload KYC document.
    
    Args:
        passenger_id: Passenger ID
        document_type: Type of document
        document_id: Document ID (PAN, Aadhaar number, etc.)
        file: Document file
        
    Returns:
        Upload result
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    # Get passenger
    passenger = state.repo.get_passenger(passenger_id)
    if not passenger:
        raise HTTPException(status_code=404, detail="Passenger not found")
    
    # Read file content
    file_content = await file.read()
    
    # Generate file path
    file_extension = file.filename.split('.')[-1] if file.filename else 'pdf'
    file_path = f"passengers/{passenger_id}/kyc/{document_type}_{datetime.utcnow().timestamp()}.{file_extension}"
    
    # Save file
    if not state.storage.save_file(file_path, file_content):
        raise HTTPException(status_code=500, detail="Failed to save file")
    
    # Create document entity
    document = Document(
        document_type=DocumentType(document_type),
        document_id=document_id,
        file_path=file_path
    )
    
    # Add to passenger documents
    passenger.documents.append(document)
    passenger.updated_at = datetime.utcnow().isoformat()
    
    # Check if KYC is complete (basic: at least one identity document)
    if any(doc.document_type in [DocumentType.PAN_CARD, DocumentType.AADHAAR] for doc in passenger.documents):
        passenger.kyc_complete = True
        passenger.status = PassengerStatus.KYC_COMPLETE
    
    state.repo.save_passenger(passenger)
    state.logger.info(f"KYC document uploaded for passenger {passenger_id}: {document_type}")
    
    return {
        "success": True,
        "file_path": file_path,
        "document_type": document_type,
        "message": "Document uploaded successfully"
    }


@app.post(
    "/idv/verify",
    status_code=status.HTTP_200_OK,
    tags=["🚴 Rider Journey"],
    summary="High-Integrity IDV (Identity Verification) for Premium tiers",
    description="""
    ## High-Integrity IDV Verification
    
    Extracts Legal Name, Gender, and ID Expiry Date from Government ID using OCR.
    Required for Premium subscription tiers.
    
    ### Business Logic:
    - **OCR Extraction**: Extracts Legal Name, Gender, ID Expiry Date from Government ID
    - **Expiry Validation**: If ID Expiry < Today, rejects verification (HTTP 403)
    - **Field Locking**: Locks profile Name and Gender fields to match extracted ID data
    - **Premium Requirement**: Required for Premium and Elite subscription tiers
    
    ### Error Responses:
    - **403 Forbidden**: ID expired - "Your ID has expired. Please upload a valid document."
    - **400 Bad Request**: OCR extraction failed or invalid document
    
    ### Example Request:
    ```json
    {
      "passenger_id": "passenger-123",
      "id_type": "AADHAAR",
      "file": "<binary_file_data>"
    }
    ```
    
    ### Example Response:
    ```json
    {
      "success": true,
      "idv_result": {
        "legal_name": "John Doe",
        "gender": "MALE",
        "id_expiry_date": "2030-01-15T00:00:00Z",
        "id_type": "AADHAAR",
        "id_number": "1234-5678-9012",
        "confidence_score": 0.95
      },
      "message": "IDV verification successful. Name and Gender fields locked."
    }
    ```
    """,
    responses={
        200: {
            "description": "IDV verification successful",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "idv_result": {
                            "legal_name": "John Doe",
                            "gender": "MALE",
                            "id_expiry_date": "2030-01-15T00:00:00Z",
                            "id_type": "AADHAAR",
                            "confidence_score": 0.95
                        }
                    }
                }
            }
        },
        403: {
            "description": "ID expired",
            "content": {
                "application/json": {
                    "example": {
                        "error": "Expired_ID",
                        "message": "Your ID has expired. Please upload a valid document.",
                        "action": "Upload a valid Government ID document"
                    }
                }
            }
        }
    }
)
async def verify_idv(
    passenger_id: str = Form(...),
    id_type: str = Form(..., description="Type of ID: AADHAAR, PAN, PASSPORT, etc."),
    file: UploadFile = File(...)
) -> Dict[str, Any]:
    """
    High-Integrity IDV (Identity Verification) for Premium tiers.
    
    Extracts Legal Name, Gender, and ID Expiry Date from Government ID using OCR.
    Locks profile Name and Gender fields to match extracted data.
    
    Args:
        passenger_id: Passenger ID
        id_type: Type of Government ID (AADHAAR, PAN, PASSPORT, etc.)
        file: Government ID document file
        
    Returns:
        IDV verification result
        
    Raises:
        HTTPException: 403 if ID expired, 400 if OCR fails
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    # Get passenger
    passenger = state.repo.get_passenger(passenger_id)
    if not passenger:
        raise HTTPException(status_code=404, detail="Passenger not found")
    
    # Check if passenger has Premium subscription
    has_premium = state.subscription_service.has_premium_access(passenger_id)
    if not has_premium:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "PREMIUM_REQUIRED",
                "message": "IDV verification is required for Premium subscription tiers",
                "action": "Subscribe to Premium or Elite tier to enable IDV verification"
            }
        )
    
    # Read file content
    file_content = await file.read()
    
    # Generate file path
    file_extension = file.filename.split('.')[-1] if file.filename else 'pdf'
    file_path = f"passengers/{passenger_id}/idv/{id_type}_{datetime.utcnow().timestamp()}.{file_extension}"
    
    # Save file
    if not state.storage.save_file(file_path, file_content):
        raise HTTPException(status_code=500, detail="Failed to save file")
    
    # Extract IDV data using OCR
    idv_result = await state.ocr_service.extract_idv_data(file_path, id_type)
    
    if not idv_result:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "OCR_EXTRACTION_FAILED",
                "message": "Failed to extract data from ID document. Please ensure the document is clear and valid."
            }
        )
    
    # Validate ID expiry
    if not idv_result.is_valid():
        raise HTTPException(
            status_code=403,
            detail={
                "error": "Expired_ID",
                "message": "Your ID has expired. Please upload a valid document.",
                "action": "Upload a valid Government ID document",
                "id_expiry_date": idv_result.id_expiry_date
            }
        )
    
    # Lock profile Name and Gender fields to match extracted ID data
    # Gender is now locked and cannot be changed after verification (Gender Spoofing Prevention)
    old_gender = passenger.gender
    passenger.name = idv_result.legal_name
    passenger.gender = idv_result.gender.value
    passenger.idv_verified = True
    passenger.idv_result = idv_result.to_dict()
    passenger.updated_at = datetime.utcnow().isoformat()
    
    # Mark gender as locked from IDV (prevents future spoofing)
    if "idv_locked_fields" not in passenger.metadata:
        passenger.metadata["idv_locked_fields"] = []
    if "gender" not in passenger.metadata["idv_locked_fields"]:
        passenger.metadata["idv_locked_fields"].append("gender")
    if "name" not in passenger.metadata["idv_locked_fields"]:
        passenger.metadata["idv_locked_fields"].append("name")
    
    # Store original gender if this is first-time verification (for audit trail)
    if old_gender and old_gender != idv_result.gender.value:
        if "gender_changes" not in passenger.metadata:
            passenger.metadata["gender_changes"] = []
        passenger.metadata["gender_changes"].append({
            "old_gender": old_gender,
            "new_gender": idv_result.gender.value,
            "changed_at": datetime.utcnow().isoformat(),
            "source": "idv_verification"
        })
    
    # Create document entity for IDV
    document = Document(
        document_type=DocumentType.AADHAAR if id_type == "AADHAAR" else DocumentType.PAN_CARD,
        document_id=idv_result.id_number,
        file_path=file_path,
        expiry_date=idv_result.id_expiry_date,
        verified=True,
        verified_at=datetime.utcnow().isoformat(),
        metadata={"idv_extraction": True, "confidence_score": idv_result.confidence_score}
    )
    
    passenger.documents.append(document)
    
    # Save passenger
    state.repo.save_passenger(passenger)
    
    state.logger.info(
        f"IDV verification completed for passenger {passenger_id}: "
        f"Name={idv_result.legal_name}, Gender={idv_result.gender.value}"
    )
    
    return {
        "success": True,
        "idv_result": idv_result.to_dict(),
        "message": "IDV verification successful. Name and Gender fields locked to match ID data."
    }


@app.get("/passenger/{passenger_id}", response_model=PassengerResponse)
async def get_passenger(passenger_id: str) -> PassengerResponse:
    """Get passenger by ID."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")

    cache_key = f"passenger_profile:{passenger_id}"
    try:
        redis = get_redis()
        cached = redis.get(cache_key)
        if cached:
            cached_data = json.loads(cached)
            return PassengerResponse(**cached_data)
    except Exception:
        pass
    
    passenger = state.repo.get_passenger(passenger_id)
    if not passenger:
        raise HTTPException(status_code=404, detail="Passenger not found")

    response_data = {
        "passenger_id": passenger.passenger_id,
        "phone_number": passenger.phone_number,
        "email": passenger.email,
        "name": passenger.name,
        "status": passenger.status.value,
        "phone_verified": passenger.phone_verified,
        "kyc_complete": passenger.kyc_complete,
    }

    try:
        redis = get_redis()
        redis.setex(cache_key, 3600, json.dumps(response_data))
    except Exception:
        pass
    
    return PassengerResponse(**response_data)


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    if not state:
        return {"status": "unhealthy", "service": "registration-passenger"}
    
    try:
        repo_status = "connected" if state.repo.ping() else "disconnected"
    except:
        repo_status = "disconnected"
    
    return {
        "status": "healthy",
        "service": "registration-passenger",
        "repository": repo_status
    }

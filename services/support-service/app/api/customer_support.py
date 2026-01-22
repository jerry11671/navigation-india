"""
Customer Support Portal API
OTP-authenticated limited access for support agents
NO sensitive data exposure, NO system overrides
"""
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime, timedelta
import secrets
import logging

from app.core.database import get_db
from app.core.redis import get_redis

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/customer-support", tags=["Customer Support"])


# Request/Response Models
class GenerateOTPRequest(BaseModel):
    customer_id: str
    support_agent_id: str


class ValidateOTPRequest(BaseModel):
    customer_id: str
    support_agent_id: str
    otp: str


class SupportSessionResponse(BaseModel):
    session_token: str
    customer_id: str
    expires_at: str
    permission_level: str


class CustomerProfileResponse(BaseModel):
    customer_id: str
    name: str
    phone: str
    email: str
    kyc_status: str
    account_created_at: str
    # Sensitive data MASKED


class RefundRequestSubmission(BaseModel):
    customer_id: str
    support_agent_id: str
    refund_amount: float
    reason: str
    evidence: dict
    related_ride_id: Optional[str] = None
    related_transaction_id: Optional[str] = None


async def verify_support_session(
    authorization: str = Header(None),
    redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Verify support agent session token"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header"
        )
    
    session_token = authorization.replace("Bearer ", "")
    
    # Check Redis for session
    session_key = f"support_session:{session_token}"
    session_data = await redis.get(session_key)
    
    if not session_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid"
        )
    
    import json
    session = json.loads(session_data)
    
    # Extend session TTL on activity
    await redis.expire(session_key, 1800)  # 30 minutes
    
    return session


@router.post("/generate-otp")
async def generate_customer_otp(
    request: GenerateOTPRequest,
    redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate OTP and send to customer's Navigate app
    NOT SMS (security: prevents SIM swap attacks)
    
    OTP sent via push notification to authenticated Navigate app
    """
    # Generate 6-digit OTP
    otp = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
    
    # Store OTP in Redis (5 minute expiry)
    otp_key = f"support_otp:{request.customer_id}:{request.support_agent_id}"
    await redis.setex(
        otp_key,
        300,  # 5 minutes
        otp
    )
    
    # Send push notification to customer's Navigate app
    # TODO: Integrate with notification service
    notification_payload = {
        "title": "Customer Support Access Request",
        "body": f"Your support OTP is: {otp}. Valid for 5 minutes. Share this with support agent only if you requested assistance.",
        "type": "SUPPORT_OTP",
        "otp": otp,
        "support_agent_id": request.support_agent_id
    }
    
    # Log OTP generation
    logger.info(
        f"Support OTP generated for customer {request.customer_id} "
        f"by agent {request.support_agent_id}"
    )
    
    # Audit log
    await _create_support_audit_log(
        event_type="OTP_GENERATED",
        support_agent_id=request.support_agent_id,
        customer_id=request.customer_id,
        details={"method": "navigate_app_push"},
        db=db
    )
    
    return {
        "success": True,
        "message": "OTP sent to customer's Navigate app",
        "expires_in_seconds": 300
    }


@router.post("/validate-otp", response_model=SupportSessionResponse)
async def validate_otp_and_create_session(
    request: ValidateOTPRequest,
    redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db)
):
    """
    Validate OTP and create support session
    
    Session grants LIMITED ACCESS for 30 minutes
    """
    otp_key = f"support_otp:{request.customer_id}:{request.support_agent_id}"
    stored_otp = await redis.get(otp_key)
    
    if not stored_otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP expired or not found"
        )
    
    if stored_otp.decode() != request.otp:
        # Log failed attempt
        await _create_support_audit_log(
            event_type="OTP_VALIDATION_FAILED",
            support_agent_id=request.support_agent_id,
            customer_id=request.customer_id,
            details={"reason": "incorrect_otp"},
            db=db
        )
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OTP"
        )
    
    # Delete OTP after successful validation
    await redis.delete(otp_key)
    
    # Get support agent permission level
    # TODO: Query from support_agents table
    permission_level = "LEVEL_1"  # Default
    
    # Create session token
    session_token = secrets.token_urlsafe(32)
    
    expires_at = datetime.utcnow() + timedelta(minutes=30)
    
    # Store session in Redis
    session_data = {
        "customer_id": request.customer_id,
        "support_agent_id": request.support_agent_id,
        "permission_level": permission_level,
        "created_at": datetime.utcnow().isoformat(),
        "expires_at": expires_at.isoformat()
    }
    
    import json
    await redis.setex(
        f"support_session:{session_token}",
        1800,  # 30 minutes
        json.dumps(session_data)
    )
    
    # Audit log
    await _create_support_audit_log(
        event_type="SESSION_CREATED",
        support_agent_id=request.support_agent_id,
        customer_id=request.customer_id,
        details={"permission_level": permission_level, "session_token": session_token[:8] + "..."},
        db=db
    )
    
    logger.info(
        f"Support session created: Agent {request.support_agent_id} "
        f"accessing customer {request.customer_id}"
    )
    
    return SupportSessionResponse(
        session_token=session_token,
        customer_id=request.customer_id,
        expires_at=expires_at.isoformat(),
        permission_level=permission_level
    )


@router.get("/customer-profile/{customer_id}")
async def get_customer_profile(
    customer_id: str,
    session: dict = Depends(verify_support_session),
    db: AsyncSession = Depends(get_db)
):
    """
    Get customer profile with MASKED sensitive data
    
    Visible:
    - Name, phone, email
    - KYC status
    - Account creation date
    
    MASKED:
    - Card numbers (only last 4 digits)
    - Bank account (only last 4 digits)
    - PAN (only last 4)
    - Aadhaar (completely hidden)
    - Payment gateway tokens
    """
    if session["customer_id"] != customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Session not authorized for this customer"
        )
    
    # TODO: Query customer from database
    # Apply data masking based on permission level
    
    profile = {
        "customer_id": customer_id,
        "name": "John Doe",  # From DB
        "phone": "+91 98765 43210",
        "email": "john@example.com",
        "kyc_status": "VERIFIED",
        "account_created_at": "2025-01-01T00:00:00Z",
        "wallet_balance": 1500.50,
        # Sensitive fields MASKED
        "payment_methods": [
            {
                "type": "CARD",
                "last_4": "1234",
                "brand": "VISA"
                # Full number NOT visible
            }
        ]
    }
    
    # Audit log
    await _create_support_audit_log(
        event_type="PROFILE_VIEWED",
        support_agent_id=session["support_agent_id"],
        customer_id=customer_id,
        details={},
        db=db
    )
    
    return profile


@router.get("/gold-premium-status/{customer_id}")
async def get_gold_premium_status(
    customer_id: str,
    session: dict = Depends(verify_support_session),
    db: AsyncSession = Depends(get_db)
):
    """
    Get Gold Premium application status
    
    Support agents can VIEW status but CANNOT:
    - Approve membership
    - Override fitness validation
    - Bypass payment
    - Modify application
    """
    if session["customer_id"] != customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Session not authorized for this customer"
        )
    
    # TODO: Query from fleet-service
    
    status_data = {
        "has_membership": True,
        "status": "PENDING_APPROVAL",
        "application_date": "2025-01-15T10:00:00Z",
        "vehicle_count": 3,
        "total_paid": 750.00,
        "is_expedited": False,
        "auto_approve_date": "2025-01-30T00:00:00Z",
        "validation_status": {
            "all_vehicles_verified": False,
            "fitness_validation_failures": [
                {
                    "vehicle_registration": "KA01AB1234",
                    "error": "Fitness certificate expired"
                }
            ]
        }
    }
    
    # Audit log
    await _create_support_audit_log(
        event_type="GOLD_PREMIUM_STATUS_VIEWED",
        support_agent_id=session["support_agent_id"],
        customer_id=customer_id,
        details={},
        db=db
    )
    
    return status_data


@router.post("/submit-refund-request")
async def submit_refund_request(
    request: RefundRequestSubmission,
    session: dict = Depends(verify_support_session),
    db: AsyncSession = Depends(get_db)
):
    """
    Submit refund request for Admin approval
    
    Support agent CANNOT approve refunds
    - Level 1: Submit request only
    - Level 3: Approve up to ₹5,000
    - Level 4: Approve any amount
    
    Refund goes to WALLET only (not bank account)
    """
    if session["customer_id"] != request.customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Session not authorized for this customer"
        )
    
    if session["support_agent_id"] != request.support_agent_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agent ID mismatch"
        )
    
    # Validate evidence provided
    if not request.evidence or len(request.evidence) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Evidence required for refund request"
        )
    
    # Create refund request (PENDING status)
    refund_request = {
        "id": secrets.token_urlsafe(16),
        "customer_id": request.customer_id,
        "support_agent_id": request.support_agent_id,
        "amount": request.refund_amount,
        "reason": request.reason,
        "evidence": request.evidence,
        "related_ride_id": request.related_ride_id,
        "related_transaction_id": request.related_transaction_id,
        "status": "PENDING_ADMIN_APPROVAL",
        "requires_level": "ADMIN_4" if request.refund_amount > 5000 else "ADMIN_3",
        "created_at": datetime.utcnow().isoformat()
    }
    
    # TODO: Store in database
    
    # Audit log
    await _create_support_audit_log(
        event_type="REFUND_REQUEST_SUBMITTED",
        support_agent_id=request.support_agent_id,
        customer_id=request.customer_id,
        details={
            "amount": request.refund_amount,
            "reason": request.reason,
            "refund_request_id": refund_request["id"]
        },
        db=db
    )
    
    logger.info(
        f"Refund request submitted: ₹{request.refund_amount} for customer {request.customer_id} "
        f"by agent {request.support_agent_id}"
    )
    
    return {
        "success": True,
        "refund_request_id": refund_request["id"],
        "status": "PENDING_ADMIN_APPROVAL",
        "requires_approval_from": refund_request["requires_level"],
        "message": f"Refund request submitted. Requires {refund_request['requires_level']} approval."
    }


@router.post("/close-session")
async def close_support_session(
    session: dict = Depends(verify_support_session),
    redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db)
):
    """Close support session manually"""
    session_token = session.get("session_token")
    
    if session_token:
        await redis.delete(f"support_session:{session_token}")
    
    # Audit log
    await _create_support_audit_log(
        event_type="SESSION_CLOSED",
        support_agent_id=session["support_agent_id"],
        customer_id=session["customer_id"],
        details={"method": "manual"},
        db=db
    )
    
    return {"success": True, "message": "Session closed"}


async def _create_support_audit_log(
    event_type: str,
    support_agent_id: str,
    customer_id: str,
    details: dict,
    db: AsyncSession
):
    """Create immutable audit log for support actions"""
    # TODO: Store in support_audit_logs table
    
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "event_type": event_type,
        "support_agent_id": support_agent_id,
        "customer_id": customer_id,
        "details": details
    }
    
    logger.info(f"Support audit: {log_entry}")
    
    # Store in database (immutable)
    # Retention: 7 years for compliance

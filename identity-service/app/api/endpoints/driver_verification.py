"""
Driver Verification API Endpoints

CHRO: Driver onboarding workflow
CLO: Compliance enforcement
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import get_redis
from app.core.config import settings
from app.services.driver_verification_service import DriverVerificationService
from app.services.document_expiry_monitor import DocumentExpiryMonitor


router = APIRouter()


class VerifyDLRequest(BaseModel):
    driver_id: str = Field(..., min_length=1, max_length=100)
    dl_number: str = Field(..., min_length=5, max_length=50)
    dob: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Date of birth in YYYY-MM-DD format")


class VerifyRCRequest(BaseModel):
    driver_id: str = Field(..., min_length=1, max_length=100)
    rc_number: str = Field(..., min_length=5, max_length=50)
    owner_name: str = Field(..., min_length=1, max_length=200)


class ReactivateDriverRequest(BaseModel):
    driver_id: str = Field(..., min_length=1, max_length=100)


def get_verification_service(
    db: AsyncSession = Depends(get_db),
    redis_client = Depends(get_redis),
) -> DriverVerificationService:
    """Dependency: Get verification service instance."""
    # In production, get these from secure config
    encryption_key = settings.SUPPORT_ENCRYPTION_KEY if hasattr(settings, 'SUPPORT_ENCRYPTION_KEY') else "PLACEHOLDER_32_BYTE_KEY_CHANGE_ME"
    digilocker_api_key = settings.DIGILOCKER_API_KEY if hasattr(settings, 'DIGILOCKER_API_KEY') else "PLACEHOLDER_DIGILOCKER_KEY"
    
    return DriverVerificationService(
        db_session=db,
        redis_client=redis_client,
        encryption_key=encryption_key,
        digilocker_api_key=digilocker_api_key,
    )


def get_expiry_monitor(
    db: AsyncSession = Depends(get_db),
    redis_client = Depends(get_redis),
) -> DocumentExpiryMonitor:
    """Dependency: Get expiry monitor instance."""
    return DocumentExpiryMonitor(
        db_session=db,
        redis_client=redis_client,
    )


@router.post("/verify/dl")
async def verify_driving_license(
    request: VerifyDLRequest,
    service: DriverVerificationService = Depends(get_verification_service),
    x_user_id: str = Header(None, alias="X-User-Id"),
) -> Dict[str, Any]:
    """
    Verify driving license via DigiLocker.
    
    CHRO: Driver onboarding step
    CLO: Legal document validation
    
    Edge Cases Handled:
    - DigiLocker timeout → Automatic retry
    - Rate limiting → Wait and retry
    - Invalid DL → Clear error message
    - Network failure → Circuit breaker
    """
    initiated_by = x_user_id or request.driver_id
    
    result = await service.verify_driving_license(
        driver_id=request.driver_id,
        dl_number=request.dl_number,
        dob=request.dob,
        initiated_by=initiated_by,
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result)
    
    return result


@router.post("/verify/rc")
async def verify_vehicle_rc(
    request: VerifyRCRequest,
    service: DriverVerificationService = Depends(get_verification_service),
    x_user_id: str = Header(None, alias="X-User-Id"),
) -> Dict[str, Any]:
    """
    Verify vehicle RC via DigiLocker.
    
    CHRO: Driver onboarding step
    CLO: Vehicle registration validation
    """
    initiated_by = x_user_id or request.driver_id
    
    result = await service.verify_vehicle_rc(
        driver_id=request.driver_id,
        rc_number=request.rc_number,
        owner_name=request.owner_name,
        initiated_by=initiated_by,
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result)
    
    return result


@router.get("/status/{driver_id}")
async def get_verification_status(
    driver_id: str,
    service: DriverVerificationService = Depends(get_verification_service),
) -> Dict[str, Any]:
    """
    Get comprehensive verification status for driver.
    
    CHRO: Track onboarding progress
    CLO: Check compliance status
    
    Returns:
    - Overall verification status
    - Individual document statuses
    - Suspension status
    - Next expiry date
    """
    return await service.get_verification_status(driver_id)


@router.get("/eligibility/{driver_id}")
async def check_driver_eligibility(
    driver_id: str,
    monitor: DocumentExpiryMonitor = Depends(get_expiry_monitor),
) -> Dict[str, Any]:
    """
    Check if driver is eligible to accept rides.
    
    CLO: Real-time compliance check
    
    Returns:
    - eligible: bool
    - reason: str
    - message: str
    
    Use this endpoint before allowing driver to go online.
    """
    return await monitor.check_driver_eligibility(driver_id)


@router.post("/reactivate")
async def reactivate_driver(
    request: ReactivateDriverRequest,
    monitor: DocumentExpiryMonitor = Depends(get_expiry_monitor),
    x_admin_id: str = Header(None, alias="X-Admin-Id"),
) -> Dict[str, Any]:
    """
    Reactivate suspended driver after document renewal.
    
    CHRO: Driver reactivation workflow
    CLO: Verify compliance before reactivation
    
    Requires: Admin authorization (X-Admin-Id header)
    
    Validates:
    - All required documents are verified
    - No documents are expired
    - Driver was previously suspended
    """
    if not x_admin_id:
        raise HTTPException(status_code=401, detail="Admin authorization required")
    
    result = await monitor.reactivate_driver(
        driver_id=request.driver_id,
        reactivated_by=x_admin_id,
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result)
    
    return result


@router.post("/admin/scan-expiring")
async def scan_expiring_documents(
    monitor: DocumentExpiryMonitor = Depends(get_expiry_monitor),
    x_admin_id: str = Header(None, alias="X-Admin-Id"),
) -> Dict[str, Any]:
    """
    Scan all documents for upcoming expiries.
    
    CLO: Daily compliance check
    
    Admin-only endpoint. Should be called daily via cron job.
    
    Returns:
    - total_scanned: int
    - expired: int
    - expiring_soon: int
    - actions_queued: int
    """
    if not x_admin_id:
        raise HTTPException(status_code=401, detail="Admin authorization required")
    
    return await monitor.scan_expiring_documents()


@router.post("/admin/process-expiry-queue")
async def process_expiry_queue(
    monitor: DocumentExpiryMonitor = Depends(get_expiry_monitor),
    x_admin_id: str = Header(None, alias="X-Admin-Id"),
) -> Dict[str, Any]:
    """
    Process queued expiry actions (reminders and suspensions).
    
    CHRO: Execute driver lifecycle actions
    
    Admin-only endpoint. Should be called hourly via cron job.
    
    Returns:
    - queue_items_processed: int
    - reminders_sent: int
    - suspensions_triggered: int
    """
    if not x_admin_id:
        raise HTTPException(status_code=401, detail="Admin authorization required")
    
    return await monitor.process_expiry_queue()

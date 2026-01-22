"""
Power of Attorney API Endpoints
Vehicle delegation with bilateral confirmation
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import logging

from app.core.database import get_db
from app.core.poa_engine import poa_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/power-of-attorney", tags=["Power of Attorney"])


# Request/Response Models
class DelegationProposalRequest(BaseModel):
    owner_id: str
    vehicle_id: str
    delegate_driver_id: str
    delegation_start: datetime
    delegation_end: datetime
    owner_signature: str
    owner_ip: str
    owner_device_info: Dict[str, Any] = {}


class DelegationProposalResponse(BaseModel):
    poa_id: str
    status: str
    driver_must_accept_by: str
    liability_terms: str
    message: str


class DriverAcceptanceRequest(BaseModel):
    poa_id: str
    driver_id: str
    driver_signature: str
    driver_ip: str
    driver_device_info: Dict[str, Any] = {}
    liability_acknowledged: bool = True


class DriverAcceptanceResponse(BaseModel):
    poa_id: str
    status: str
    requires_admin_approval: bool
    delegation_start: str
    delegation_end: str
    message: str


class DriverRejectionRequest(BaseModel):
    poa_id: str
    driver_id: str
    rejection_reason: str


class DelegationCancellationRequest(BaseModel):
    poa_id: str
    cancelled_by_id: str
    cancelled_by_type: str  # OWNER, DRIVER, ADMIN
    cancellation_reason: str


class CancellationResponse(BaseModel):
    poa_id: str
    status: str
    penalty_amount: float
    penalty_charged_to: Optional[str]
    message: str


class AuditLogEntry(BaseModel):
    event_id: int
    event_type: str
    actor_id: str
    actor_type: str
    timestamp: str
    ip_address: Optional[str]
    device_fingerprint: Optional[str]
    event_data: Dict[str, Any]
    retention_until: str


@router.post("/propose", response_model=DelegationProposalResponse)
async def propose_delegation(
    request: DelegationProposalRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Owner proposes vehicle delegation to verified driver
    
    Validations:
    - Owner has active Gold Premium membership
    - Vehicle is verified and available
    - Driver is verified
    - No time conflicts
    - No booking conflicts
    
    Creates:
    - POA record with PROPOSED status
    - Validation record
    - Audit log entry
    - Notification to driver
    
    Driver must accept within 48 hours
    """
    try:
        result = await poa_engine.propose_delegation(
            owner_id=request.owner_id,
            vehicle_id=request.vehicle_id,
            delegate_driver_id=request.delegate_driver_id,
            delegation_start=request.delegation_start,
            delegation_end=request.delegation_end,
            owner_signature=request.owner_signature,
            owner_ip=request.owner_ip,
            owner_device_info=request.owner_device_info,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error proposing delegation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to propose delegation"
        )


@router.post("/accept", response_model=DriverAcceptanceResponse)
async def driver_accept_delegation(
    request: DriverAcceptanceRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Driver accepts vehicle delegation (bilateral confirmation)
    
    Requirements:
    - Driver must acknowledge liability terms
    - Digital signature required
    - Device information captured
    
    Validations:
    - Proposal not expired (48 hours)
    - Driver is authorized
    - No time conflicts
    - No active rides at delegation start
    
    Security:
    - Flags suspicious activity
    - Requires admin approval if fraud detected
    
    Updates:
    - POA status to ACTIVE (or PENDING_ADMIN_APPROVAL)
    - Vehicle status to DELEGATED
    - Audit log with driver signature
    """
    try:
        result = await poa_engine.driver_accept_delegation(
            poa_id=request.poa_id,
            driver_id=request.driver_id,
            driver_signature=request.driver_signature,
            driver_ip=request.driver_ip,
            driver_device_info=request.driver_device_info,
            liability_acknowledged=request.liability_acknowledged,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error accepting delegation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to accept delegation"
        )


@router.post("/reject")
async def driver_reject_delegation(
    request: DriverRejectionRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Driver rejects vehicle delegation proposal
    
    - Updates POA status to REJECTED
    - Audit log with rejection reason
    - Notification to owner
    """
    try:
        result = await poa_engine.driver_reject_delegation(
            poa_id=request.poa_id,
            driver_id=request.driver_id,
            rejection_reason=request.rejection_reason,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error rejecting delegation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reject delegation"
        )


@router.post("/cancel", response_model=CancellationResponse)
async def cancel_delegation(
    request: DelegationCancellationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Cancel delegation (Owner, Driver, or Admin)
    
    Cancellation penalties:
    - Driver cancels <12h before start: ₹500 penalty
    - Owner cancels <24h before start: ₹500 paid to driver
    - ≥24h notice: No penalty
    
    Updates:
    - POA status to CANCELLED
    - Vehicle status back to ACTIVE
    - Audit log with reason
    """
    try:
        result = await poa_engine.cancel_delegation(
            poa_id=request.poa_id,
            cancelled_by_id=request.cancelled_by_id,
            cancelled_by_type=request.cancelled_by_type,
            cancellation_reason=request.cancellation_reason,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error cancelling delegation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel delegation"
        )


@router.get("/audit-trail/{poa_id}", response_model=List[AuditLogEntry])
async def get_delegation_audit_trail(
    poa_id: str,
    requester_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get complete 7-year audit trail for delegation
    
    Authorization:
    - Only owner, driver, or admin can view
    
    Returns:
    - Immutable audit log entries
    - All events with timestamps, IPs, signatures
    - Device fingerprints for security
    - GPS coordinates if available
    
    Use cases:
    - Legal disputes
    - Insurance claims
    - Fraud investigation
    - Compliance verification
    """
    try:
        audit_trail = await poa_engine.get_delegation_audit_trail(
            poa_id=poa_id,
            requester_id=requester_id,
            db=db
        )
        return audit_trail
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error fetching audit trail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch audit trail"
        )


@router.get("/pending/{driver_id}")
async def get_pending_delegations(
    driver_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all pending delegation proposals for driver"""
    from app.models.database import PowerOfAttorney
    from sqlalchemy import select, and_
    
    try:
        query = select(PowerOfAttorney).where(
            and_(
                PowerOfAttorney.delegate_driver_id == driver_id,
                PowerOfAttorney.status == 'PROPOSED',
                PowerOfAttorney.driver_acceptance_status == 'PENDING'
            )
        ).order_by(PowerOfAttorney.proposed_by_owner_at.desc())
        
        result = await db.execute(query)
        delegations = result.scalars().all()
        
        return {
            "pending_count": len(delegations),
            "delegations": [
                {
                    "poa_id": str(d.id),
                    "vehicle_id": str(d.vehicle_id),
                    "owner_id": str(d.owner_id),
                    "delegation_start": d.delegation_start.isoformat(),
                    "delegation_end": d.delegation_end.isoformat(),
                    "proposed_at": d.proposed_by_owner_at.isoformat(),
                    "expires_at": (d.proposed_by_owner_at + datetime.timedelta(hours=48)).isoformat(),
                    "liability_terms": d.liability_terms
                }
                for d in delegations
            ]
        }
    except Exception as e:
        logger.error(f"Error fetching pending delegations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch pending delegations"
        )


@router.get("/active/{owner_id}")
async def get_active_delegations_for_owner(
    owner_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all active delegations for vehicle owner"""
    from app.models.database import PowerOfAttorney
    from sqlalchemy import select, and_
    
    try:
        query = select(PowerOfAttorney).where(
            and_(
                PowerOfAttorney.owner_id == owner_id,
                PowerOfAttorney.status == 'ACTIVE'
            )
        ).order_by(PowerOfAttorney.delegation_start.desc())
        
        result = await db.execute(query)
        delegations = result.scalars().all()
        
        return {
            "active_count": len(delegations),
            "delegations": [
                {
                    "poa_id": str(d.id),
                    "vehicle_id": str(d.vehicle_id),
                    "driver_id": str(d.delegate_driver_id),
                    "delegation_start": d.delegation_start.isoformat(),
                    "delegation_end": d.delegation_end.isoformat(),
                    "activated_at": d.activated_at.isoformat() if d.activated_at else None
                }
                for d in delegations
            ]
        }
    except Exception as e:
        logger.error(f"Error fetching active delegations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch active delegations"
        )

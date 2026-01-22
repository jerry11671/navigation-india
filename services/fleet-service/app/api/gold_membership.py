"""
Gold Premium Membership API Endpoints
Multi-vehicle owner membership management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
import logging

from app.core.database import get_db
from app.core.gold_membership_engine import gold_membership_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/gold-membership", tags=["Gold Premium Membership"])


# Request/Response Models
class MembershipApplicationRequest(BaseModel):
    owner_id: str
    vehicle_ids: List[str] = Field(..., min_items=2)
    is_expedited: bool = False


class MembershipApplicationResponse(BaseModel):
    membership_id: str
    vehicle_count: int
    base_amount: float
    expedite_amount: float
    total_amount: float
    is_expedited: bool
    status: str
    auto_approve_date: Optional[str]
    message: str


class PaymentRequest(BaseModel):
    membership_id: str
    payment_amount: float
    payment_transaction_id: str


class PaymentResponse(BaseModel):
    membership_id: str
    status: str
    payment_received: float
    approved_at: Optional[str]
    auto_approve_date: Optional[str]
    valid_from: Optional[str]
    valid_until: Optional[str]
    message: str


class RenewalRequest(BaseModel):
    owner_id: str
    membership_id: str
    is_expedited: bool = False


class RenewalResponse(BaseModel):
    membership_id: str
    vehicle_count: int
    renewal_amount: float
    current_expiry: Optional[str]
    new_expiry: Optional[str]
    status: str
    message: str


class MembershipValidityResponse(BaseModel):
    has_membership: bool
    status: Optional[str]
    valid_until: Optional[str]
    days_remaining: Optional[int]
    warning: Optional[str]
    can_create_delegations: bool
    message: Optional[str]


class PrivilegeResponse(BaseModel):
    code: str
    title: str
    description: str
    config: Optional[dict] = None


class PricingConfigResponse(BaseModel):
    base_price_per_vehicle: float
    expedite_fee_per_vehicle: float
    renewal_fee_per_vehicle: float
    membership_duration_months: int
    auto_approve_days: int
    min_vehicles_required: int


@router.get("/pricing", response_model=PricingConfigResponse)
async def get_pricing_config(db: AsyncSession = Depends(get_db)):
    """
    Get current Gold Premium pricing configuration
    Public endpoint for transparency
    """
    try:
        config = await gold_membership_engine.get_pricing_config(db)
        return config
    except Exception as e:
        logger.error(f"Error fetching pricing config: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch pricing configuration"
        )


@router.post("/apply", response_model=MembershipApplicationResponse)
async def apply_for_membership(
    request: MembershipApplicationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Apply for Gold Premium membership
    
    Requirements:
    - Minimum 2 vehicles
    - All vehicles must be verified
    - Owner must not have existing pending/active membership
    
    Pricing:
    - Base: ₹250 per vehicle for 6 months
    - Expedite: ₹2,500 per vehicle for same-day approval
    - Regular: 15-day auto-approval wait
    """
    try:
        result = await gold_membership_engine.apply_for_membership(
            owner_id=request.owner_id,
            vehicle_ids=request.vehicle_ids,
            is_expedited=request.is_expedited,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error applying for membership: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process membership application"
        )


@router.post("/payment", response_model=PaymentResponse)
async def process_membership_payment(
    request: PaymentRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Process membership payment
    
    - Validates full payment received
    - Expedited: Immediately activates membership
    - Regular: Moves to pending approval (15-day auto-approve)
    """
    try:
        result = await gold_membership_engine.process_membership_payment(
            membership_id=request.membership_id,
            payment_amount=Decimal(str(request.payment_amount)),
            payment_transaction_id=request.payment_transaction_id,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error processing payment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process payment"
        )


@router.post("/renew", response_model=RenewalResponse)
async def renew_membership(
    request: RenewalRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Renew existing Gold Premium membership
    
    - Renewal fee: ₹25 per vehicle
    - Calculates based on current active vehicle count
    - Early renewal extends from current expiry date
    - 7-day grace period after expiry
    """
    try:
        result = await gold_membership_engine.renew_membership(
            owner_id=request.owner_id,
            membership_id=request.membership_id,
            is_expedited=request.is_expedited,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error renewing membership: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to renew membership"
        )


@router.get("/validity/{owner_id}", response_model=MembershipValidityResponse)
async def check_membership_validity(
    owner_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Check if owner has valid Gold Premium membership
    
    Returns:
    - Membership status
    - Expiry details
    - Warning if expiring within 7 days
    - Whether owner can create delegations
    """
    try:
        result = await gold_membership_engine.check_membership_validity(
            owner_id=owner_id,
            db=db
        )
        return result
    except Exception as e:
        logger.error(f"Error checking membership validity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check membership validity"
        )


@router.get("/privileges", response_model=List[PrivilegeResponse])
async def get_membership_privileges(db: AsyncSession = Depends(get_db)):
    """
    Get list of Gold Premium membership privileges
    
    Privileges:
    - Multi-vehicle Power of Attorney
    - Zero commission (default, configurable)
    - Priority support
    - Advanced analytics
    - Bulk operations
    - Custom insurance plans
    - Expedited verification
    - API access
    """
    try:
        privileges = await gold_membership_engine.get_membership_privileges(db)
        return privileges
    except Exception as e:
        logger.error(f"Error fetching privileges: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch membership privileges"
        )


@router.post("/admin/auto-approve")
async def run_auto_approvals(db: AsyncSession = Depends(get_db)):
    """
    Run auto-approval process for memberships pending 15 days
    
    Admin/System endpoint - run as scheduled job
    """
    try:
        approved_count = await gold_membership_engine.process_auto_approvals(db)
        return {
            "approved_count": approved_count,
            "message": f"Auto-approved {approved_count} memberships"
        }
    except Exception as e:
        logger.error(f"Error running auto-approvals: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to run auto-approvals"
        )

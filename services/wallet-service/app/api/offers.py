"""
Offer Management API Endpoints
Promo codes with cashback and ride requirements
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
import logging

from app.core.database import get_db
from app.core.offer_engine import offer_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/offers", tags=["Offers"])


# Request/Response Models
class CreateOfferRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=20)
    title: str
    description: Optional[str] = None
    cashback_percentage: float = Field(..., gt=0, le=100)
    required_rides: int = Field(..., gt=0)
    completion_days: Optional[int] = None
    total_cap: float = Field(..., gt=0)
    consecutive: bool = False
    target_user_type: str = "CUSTOMER"
    valid_days: int = Field(..., gt=0)
    min_ride_value: float = Field(default=0)
    max_cashback_per_ride: float = Field(default=1000)


class CreateOfferResponse(BaseModel):
    offer_id: str
    code: str
    cashback_percentage: float
    required_rides: int
    total_cap: float
    status: str


class ApplyPromoRequest(BaseModel):
    user_id: str
    promo_code: str


class PromoApplicationResponse(BaseModel):
    promo_usage_id: str
    code: str
    title: str
    cashback_percentage: float
    rides_required: int
    rides_completed: int
    expires_at: Optional[str]
    status: str


class ProcessRideRequest(BaseModel):
    user_id: str
    ride_id: str
    ride_fare: float


class CashbackResult(BaseModel):
    promo_code: str
    cashback_amount: float
    rides_completed: int
    rides_required: int
    status: str
    total_cashback: float


class OfferDetails(BaseModel):
    offer_id: str
    code: str
    title: str
    description: Optional[str]
    cashback_percentage: float
    required_rides: int
    required_consecutive: bool
    completion_days: Optional[int]
    min_ride_value: float
    max_cashback_per_ride: float
    total_cap: float
    remaining_cap: float
    valid_until: str
    user_status: str
    progress: Optional[dict]


@router.post("/create", response_model=CreateOfferResponse)
async def create_offer(
    request: CreateOfferRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Create new promotional offer (Admin only)
    
    Examples:
    - "ASDCVB": 5% cashback for 3 rides in 5 days
    - "NEWUSER20": 4% cashback for 5 consecutive rides
    - "FESTIVAL50": 10% cashback for 10 rides in 30 days
    
    Configuration:
    - Cashback percentage (0-100%)
    - Required rides count
    - Consecutive requirement
    - Completion days (optional)
    - Total offer cap (₹2,00,000 max)
    - Min ride value
    - Max cashback per ride
    """
    try:
        result = await offer_engine.create_offer(
            code=request.code,
            title=request.title,
            cashback_percentage=Decimal(str(request.cashback_percentage)),
            required_rides=request.required_rides,
            completion_days=request.completion_days,
            total_cap=Decimal(str(request.total_cap)),
            consecutive=request.consecutive,
            target_user_type=request.target_user_type,
            valid_days=request.valid_days,
            min_ride_value=Decimal(str(request.min_ride_value)),
            max_cashback_per_ride=Decimal(str(request.max_cashback_per_ride)),
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating offer: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create offer"
        )


@router.post("/apply", response_model=PromoApplicationResponse)
async def apply_promo_code(
    request: ApplyPromoRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Apply promo code to user account
    
    Validations:
    - Promo code is valid and active
    - User hasn't already used this code
    - Offer cap not reached
    
    Creates:
    - User promo usage tracking record
    - Sets expiry if completion days specified
    - Status: ACTIVE
    """
    try:
        result = await offer_engine.apply_promo_code(
            user_id=request.user_id,
            promo_code=request.promo_code,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error applying promo code: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to apply promo code"
        )


@router.post("/process-ride", response_model=List[CashbackResult])
async def process_ride_for_offers(
    request: ProcessRideRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Process completed ride for active offers
    
    - Checks all active offers for user
    - Validates ride meets requirements
    - Calculates and credits cashback
    - Updates offer progress
    - Auto-completes offer if rides target reached
    - Auto-expires offer if cap reached
    - Handles consecutive ride tracking
    
    Returns:
    - List of cashback credited for each offer
    """
    try:
        results = await offer_engine.process_ride_for_offers(
            user_id=request.user_id,
            ride_id=request.ride_id,
            ride_fare=Decimal(str(request.ride_fare)),
            db=db
        )
        return results
    except Exception as e:
        logger.error(f"Error processing ride for offers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process ride for offers"
        )


@router.get("/available/{user_id}", response_model=List[OfferDetails])
async def get_available_offers(
    user_id: str,
    user_type: str = "CUSTOMER",
    db: AsyncSession = Depends(get_db)
):
    """
    Get all available offers for user
    
    Returns:
    - Active offers user can apply
    - Offers user is currently progressing
    - Excludes expired or already used offers
    
    Each offer includes:
    - Details and requirements
    - User's progress (if applied)
    - Remaining offer cap
    - Expiry date
    """
    try:
        offers = await offer_engine.get_active_offers_for_user(
            user_id=user_id,
            user_type=user_type,
            db=db
        )
        return offers
    except Exception as e:
        logger.error(f"Error fetching available offers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch available offers"
        )


@router.get("/my-progress/{user_id}")
async def get_user_offer_progress(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's progress on all active and completed offers
    
    Returns:
    - Active offers with ride progress
    - Completed offers with total cashback
    - Expired offers
    """
    from app.models.database import UserPromoUsage, PromoOffer
    from sqlalchemy import select
    
    try:
        query = select(UserPromoUsage).where(
            UserPromoUsage.user_id == user_id
        ).order_by(UserPromoUsage.activated_at.desc())
        
        result = await db.execute(query)
        usages = result.scalars().all()
        
        progress_list = []
        for usage in usages:
            # Get offer details
            offer_query = select(PromoOffer).where(PromoOffer.id == usage.promo_id)
            offer_result = await db.execute(offer_query)
            offer = offer_result.scalar_one_or_none()
            
            if not offer:
                continue
            
            progress_list.append({
                "code": offer.code,
                "title": offer.title,
                "status": usage.status,
                "rides_completed": usage.rides_completed,
                "rides_required": usage.rides_required,
                "consecutive_streak": usage.consecutive_streak,
                "total_cashback_earned": float(usage.total_cashback_earned),
                "activated_at": usage.activated_at.isoformat(),
                "expires_at": usage.expires_at.isoformat() if usage.expires_at else None,
                "completed_at": usage.completed_at.isoformat() if usage.completed_at else None,
                "last_ride_at": usage.last_ride_at.isoformat() if usage.last_ride_at else None
            })
        
        return {
            "total_offers": len(progress_list),
            "offers": progress_list
        }
    except Exception as e:
        logger.error(f"Error fetching user offer progress: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch offer progress"
        )

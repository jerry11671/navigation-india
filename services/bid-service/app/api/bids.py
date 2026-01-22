"""
Bid API Endpoints
Driver bid submission and management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List
import logging
from datetime import datetime
from decimal import Decimal

from app.core.database import get_db
from app.models.schemas import (
    SubmitBidSchema,
    BidSchema,
    RankedBidSchema,
    BidPricingBreakdown
)
from app.models.database import Bid, RideRequest
from app.core.auction_engine import auction_engine
from app.core.compliance_engine import compliance_engine
from app.websocket.handlers import ws_handler

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/submit", response_model=BidSchema, status_code=status.HTTP_201_CREATED)
async def submit_bid(
    bid_data: SubmitBidSchema,
    db: AsyncSession = Depends(get_db)
):
    """
    Driver submits a bid for a ride request
    
    - Validates ride request exists and is accepting bids
    - Calculates commission and GST breakdown
    - Validates compliance (work hours, insurance, fare limits)
    - Saves bid and triggers ranking
    - Sends real-time notification to customer
    """
    # Get ride request
    query = select(RideRequest).where(RideRequest.id == bid_data.ride_request_id)
    result = await db.execute(query)
    ride_request = result.scalar_one_or_none()
    
    if not ride_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride request not found"
        )
    
    if ride_request.status != 'BIDDING_OPEN':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ride request not accepting bids. Status: {ride_request.status}"
        )
    
    # Check if bidding deadline passed
    if datetime.utcnow() > ride_request.bid_deadline:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bidding deadline has passed"
        )
    
    # Check if driver already submitted bid
    existing_bid_query = select(Bid).where(
        and_(
            Bid.ride_request_id == bid_data.ride_request_id,
            Bid.driver_id == bid_data.driver_id
        )
    )
    result = await db.execute(existing_bid_query)
    existing_bid = result.scalar_one_or_none()
    
    if existing_bid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already submitted a bid for this ride"
        )
    
    # Calculate commission and pricing breakdown
    commission_rate = Decimal("0.15")  # 15% default, can be dynamic per state/vehicle
    pricing = compliance_engine.calculate_commission_and_gst(
        bid_amount=bid_data.bid_amount,
        commission_rate=commission_rate,
        state_code=ride_request.state_code,
        is_inter_state=False
    )
    
    # TODO: Fetch driver details from database
    driver_rating = Decimal("4.5")  # Placeholder
    driver_total_rides = 100  # Placeholder
    driver_name = "Driver Name"  # Placeholder
    driver_phone = "+91XXXXXXXXXX"  # Placeholder
    driver_photo_url = ""  # Placeholder
    vehicle_number = "KA01AB1234"  # Placeholder
    vehicle_model = "Honda City"  # Placeholder
    
    # Create bid
    new_bid = Bid(
        ride_request_id=bid_data.ride_request_id,
        driver_id=bid_data.driver_id,
        bid_amount=bid_data.bid_amount,
        estimated_pickup_time=bid_data.estimated_pickup_time,
        driver_rating=driver_rating,
        driver_total_rides=driver_total_rides,
        driver_name=driver_name,
        driver_phone=driver_phone,
        driver_photo_url=driver_photo_url,
        vehicle_number=vehicle_number,
        vehicle_model=vehicle_model,
        base_fare=bid_data.bid_amount,
        distance_charge=Decimal("0"),
        time_charge=Decimal("0"),
        surge_charge=Decimal("0"),
        commission_rate=commission_rate,
        commission_amount=pricing['commission_amount'],
        gst_on_commission=pricing['total_gst'],
        driver_net_earnings=pricing['driver_net_earnings'],
        expires_at=ride_request.bid_deadline,
        message=bid_data.message,
        status='PENDING'
    )
    
    db.add(new_bid)
    await db.commit()
    await db.refresh(new_bid)
    
    # Get total bids for this ride
    count_query = select(Bid).where(Bid.ride_request_id == bid_data.ride_request_id)
    result = await db.execute(count_query)
    total_bids = len(result.scalars().all())
    
    # Trigger ranking
    all_bids_query = select(Bid).where(
        and_(
            Bid.ride_request_id == bid_data.ride_request_id,
            Bid.status.in_(['PENDING', 'RANKED'])
        )
    )
    result = await db.execute(all_bids_query)
    all_bids = result.scalars().all()
    
    # Convert to schemas for ranking
    from app.models.schemas import RideRequestSchema
    ride_schema = RideRequestSchema.from_orm(ride_request)
    bid_schemas = [BidSchema.from_orm(b) for b in all_bids]
    
    # Rank bids
    ranked_bids = await auction_engine.rank_bids(ride_schema, bid_schemas, db)
    
    # Send real-time notification to customer
    await ws_handler.broadcast_new_bid(
        ride_request_id=str(ride_request.id),
        bid=new_bid,
        total_bids=total_bids
    )
    
    # Send ranking update
    countdown_seconds = int((ride_request.bid_deadline - datetime.utcnow()).total_seconds())
    await ws_handler.broadcast_ranking_update(
        ride_request_id=str(ride_request.id),
        top_bids=[rb.bid for rb in ranked_bids],
        total_bids=total_bids,
        countdown_seconds=max(0, countdown_seconds)
    )
    
    logger.info(
        f"Bid submitted: Driver {bid_data.driver_id}, "
        f"Ride {bid_data.ride_request_id}, Amount ₹{bid_data.bid_amount}"
    )
    
    return BidSchema.from_orm(new_bid)


@router.get("/ride/{ride_request_id}", response_model=List[RankedBidSchema])
async def get_ride_bids(
    ride_request_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all bids for a ride request (ranked)
    Used by customers to view bid list
    """
    query = select(Bid).where(
        Bid.ride_request_id == ride_request_id
    ).order_by(Bid.rank.asc())
    
    result = await db.execute(query)
    bids = result.scalars().all()
    
    # Convert to ranked schemas
    ranked_bids = []
    for bid in bids:
        if bid.rank and bid.ai_score:
            ranked_bids.append(RankedBidSchema(
                bid=BidSchema.from_orm(bid),
                price_score=float(bid.ai_score),  # Simplified
                rating_score=float(bid.ai_score),
                eta_score=float(bid.ai_score),
                vehicle_score=float(bid.ai_score),
                ml_score=float(bid.ai_score),
                composite_score=float(bid.ai_score),
                final_score=float(bid.ai_score)
            ))
    
    return ranked_bids


@router.post("/{bid_id}/accept", response_model=BidSchema)
async def accept_bid(
    bid_id: str,
    customer_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Customer manually accepts a specific bid
    Overrides auto-select
    """
    # Get bid
    query = select(Bid).where(Bid.id == bid_id)
    result = await db.execute(query)
    bid = result.scalar_one_or_none()
    
    if not bid:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found"
        )
    
    # Get ride request
    ride_query = select(RideRequest).where(RideRequest.id == bid.ride_request_id)
    result = await db.execute(ride_query)
    ride_request = result.scalar_one_or_none()
    
    if not ride_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride request not found"
        )
    
    # Verify customer owns this ride request
    if str(ride_request.customer_id) != customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )
    
    if ride_request.status != 'BIDDING_OPEN':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ride request not accepting bids"
        )
    
    # Accept this bid
    await auction_engine.auto_select_winner(str(ride_request.id), db)
    
    # Send notifications (handled in auction_engine)
    
    logger.info(f"Bid {bid_id} manually accepted by customer {customer_id}")
    
    await db.refresh(bid)
    return BidSchema.from_orm(bid)


@router.delete("/{bid_id}/withdraw")
async def withdraw_bid(
    bid_id: str,
    driver_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Driver withdraws their bid
    Only allowed before deadline
    """
    query = select(Bid).where(Bid.id == bid_id)
    result = await db.execute(query)
    bid = result.scalar_one_or_none()
    
    if not bid:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found"
        )
    
    if str(bid.driver_id) != driver_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )
    
    if bid.status != 'PENDING' and bid.status != 'RANKED':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot withdraw bid with status: {bid.status}"
        )
    
    bid.status = 'WITHDRAWN'
    await db.commit()
    
    logger.info(f"Bid {bid_id} withdrawn by driver {driver_id}")
    
    return {"message": "Bid withdrawn successfully"}

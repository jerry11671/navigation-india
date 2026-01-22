"""
Ride Request API Endpoints
Customer ride request creation and management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import logging
from datetime import datetime, timedelta
from decimal import Decimal

from app.core.database import get_db
from app.models.schemas import (
    CreateRideRequestSchema,
    RideRequestSchema,
    VehicleType
)
from app.models.database import RideRequest
from app.core.auction_engine import auction_engine
from app.websocket.handlers import ws_handler

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/request", response_model=RideRequestSchema, status_code=status.HTTP_201_CREATED)
async def create_ride_request(
    ride_data: CreateRideRequestSchema,
    db: AsyncSession = Depends(get_db)
):
    """
    Create new ride request and open bidding
    
    - Creates ride request in database
    - Calculates estimated fare based on distance
    - Sets bid deadline
    - Notifies nearby drivers via WebSocket
    - Schedules auto-select after deadline
    """
    # Calculate estimated distance and fare
    # TODO: Integrate with Google Maps API for accurate distance/duration
    estimated_distance_km = Decimal("10.5")  # Placeholder
    estimated_duration_min = 25  # Placeholder
    
    # Base fare calculation (simplified - should be dynamic per city/vehicle)
    base_fare_rates = {
        VehicleType.AUTO: Decimal("30"),  # ₹30 base
        VehicleType.SEDAN: Decimal("50"),  # ₹50 base
        VehicleType.SUV: Decimal("80"),  # ₹80 base
        VehicleType.BIKE: Decimal("20"),  # ₹20 base
    }
    
    per_km_rates = {
        VehicleType.AUTO: Decimal("10"),
        VehicleType.SEDAN: Decimal("12"),
        VehicleType.SUV: Decimal("15"),
        VehicleType.BIKE: Decimal("7"),
    }
    
    base_fare = base_fare_rates.get(ride_data.vehicle_type, Decimal("50"))
    per_km_rate = per_km_rates.get(ride_data.vehicle_type, Decimal("12"))
    
    estimated_base_fare = base_fare + (estimated_distance_km * per_km_rate)
    
    # Apply surge if needed (default 1.0x)
    surge_multiplier = Decimal("1.0")  # TODO: Calculate from demand/supply
    
    # Set bid deadline
    bid_deadline = datetime.utcnow() + timedelta(seconds=ride_data.bid_deadline_seconds)
    
    # Create ride request
    new_ride_request = RideRequest(
        customer_id=ride_data.customer_id,
        pickup_location=f"POINT({ride_data.pickup_location.lng} {ride_data.pickup_location.lat})",
        pickup_address=ride_data.pickup_location.address,
        drop_location=f"POINT({ride_data.drop_location.lng} {ride_data.drop_location.lat})",
        drop_address=ride_data.drop_location.address,
        vehicle_type=ride_data.vehicle_type.value,
        estimated_distance_km=estimated_distance_km,
        estimated_duration_min=estimated_duration_min,
        estimated_base_fare=estimated_base_fare,
        max_budget=ride_data.max_budget,
        surge_multiplier=surge_multiplier,
        bid_deadline=bid_deadline,
        auto_select_enabled=ride_data.auto_select_enabled,
        min_bids_required=ride_data.min_bids_required,
        state_code=ride_data.state_code,
        status='BIDDING_OPEN',
        metadata=ride_data.metadata
    )
    
    db.add(new_ride_request)
    await db.commit()
    await db.refresh(new_ride_request)
    
    # Notify drivers in nearby zones via WebSocket
    # TODO: Calculate zone_id based on pickup location
    zone_id = "zone_bangalore_central"  # Placeholder
    
    countdown_seconds = ride_data.bid_deadline_seconds
    
    await ws_handler.notify_new_ride_request(
        zone_id=zone_id,
        ride_request=new_ride_request,
        countdown_seconds=countdown_seconds
    )
    
    # Schedule auto-select after deadline
    if ride_data.auto_select_enabled:
        await auction_engine.schedule_auto_select(
            ride_request_id=str(new_ride_request.id),
            deadline_seconds=countdown_seconds,
            db=db
        )
    
    logger.info(
        f"Ride request created: {new_ride_request.id}, "
        f"Customer: {ride_data.customer_id}, "
        f"Estimated fare: ₹{estimated_base_fare}, "
        f"Bidding deadline: {bid_deadline}"
    )
    
    return RideRequestSchema.from_orm(new_ride_request)


@router.get("/{ride_request_id}", response_model=RideRequestSchema)
async def get_ride_request(
    ride_request_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get ride request details"""
    query = select(RideRequest).where(RideRequest.id == ride_request_id)
    result = await db.execute(query)
    ride_request = result.scalar_one_or_none()
    
    if not ride_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride request not found"
        )
    
    return RideRequestSchema.from_orm(ride_request)


@router.get("/customer/{customer_id}", response_model=List[RideRequestSchema])
async def get_customer_ride_requests(
    customer_id: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """Get all ride requests for a customer"""
    query = select(RideRequest).where(
        RideRequest.customer_id == customer_id
    ).order_by(RideRequest.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    ride_requests = result.scalars().all()
    
    return [RideRequestSchema.from_orm(rr) for rr in ride_requests]


@router.post("/{ride_request_id}/cancel")
async def cancel_ride_request(
    ride_request_id: str,
    customer_id: str,
    reason: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Customer cancels ride request
    Applies cancellation penalty if applicable
    """
    query = select(RideRequest).where(RideRequest.id == ride_request_id)
    result = await db.execute(query)
    ride_request = result.scalar_one_or_none()
    
    if not ride_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride request not found"
        )
    
    if str(ride_request.customer_id) != customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )
    
    if ride_request.status in ['RIDE_COMPLETED', 'CANCELLED_CUSTOMER', 'CANCELLED_DRIVER']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel ride with status: {ride_request.status}"
        )
    
    # Calculate cancellation penalty
    from app.core.compliance_engine import compliance_engine
    penalty = await compliance_engine.validate_cancellation_penalty(
        ride_request_id,
        customer_id,
        db
    )
    
    # Update status
    ride_request.status = 'CANCELLED_CUSTOMER'
    ride_request.metadata['cancellation_reason'] = reason
    ride_request.metadata['cancellation_penalty'] = float(penalty)
    
    await db.commit()
    
    # Notify matched driver if any
    if ride_request.matched_driver_id:
        await ws_handler.send_to_driver(
            str(ride_request.matched_driver_id),
            {
                'type': 'RIDE_CANCELLED',
                'ride_request_id': str(ride_request.id),
                'reason': 'Customer cancelled',
                'penalty': float(penalty)
            }
        )
    
    logger.info(
        f"Ride request {ride_request_id} cancelled by customer {customer_id}. "
        f"Penalty: ₹{penalty}"
    )
    
    return {
        "message": "Ride cancelled successfully",
        "cancellation_penalty": float(penalty)
    }

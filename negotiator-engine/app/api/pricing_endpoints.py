"""
Pricing API Endpoints

Endpoints for cargo, scheduled, and dynamic commission pricing.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.brain.cargo_pricing import (
    calculate_cargo_price,
    VolumeCategory,
    FragilityLevel,
    UrgencyLevel,
)
from app.brain.scheduled_pricing import (
    calculate_scheduled_price,
    calculate_cancellation_fee,
)
from app.brain.pricing_quantum import calculate_price


router = APIRouter()


# Request Models
class CargoPriceRequest(BaseModel):
    distance_km: float = Field(..., gt=0, description="Distance in kilometers")
    duration_min: float = Field(..., gt=0, description="Duration in minutes")
    weight_kg: float = Field(..., gt=0, description="Package weight in kg")
    volume_category: str = Field(..., description="envelope|small_box|medium_box|large_box|oversized")
    fragility: str = Field(default="standard", description="standard|fragile|high_value|perishable")
    urgency: str = Field(default="same_day", description="same_day|express_2h|express_1h|instant")
    declared_value_inr: float = Field(default=0.0, ge=0, description="Declared value for insurance")
    loading_time_min: int = Field(default=0, ge=0, description="Loading/unloading time")
    num_floors: int = Field(default=0, ge=0, description="Number of floors (stairs)")
    num_stops: int = Field(default=1, ge=1, description="Number of delivery stops")
    requires_proof: bool = Field(default=False, description="Requires proof of delivery")
    is_return_trip: bool = Field(default=False, description="Is this a return trip")
    surge_multiplier: float = Field(default=1.0, ge=0.8, le=2.0, description="Market surge")


class ScheduledPriceRequest(BaseModel):
    distance_km: float = Field(..., gt=0, description="Distance in kilometers")
    duration_min: float = Field(..., gt=0, description="Duration in minutes")
    pickup_datetime: str = Field(..., description="ISO format pickup time")
    mode: str = Field(default="private", description="private|shared")
    pickup_lat: Optional[float] = Field(default=None, description="Pickup latitude")
    pickup_lng: Optional[float] = Field(default=None, description="Pickup longitude")
    is_night: bool = Field(default=False, description="Night time pricing")
    is_rain: bool = Field(default=False, description="Weather pricing")
    driver_tier: str = Field(default="BASIC", description="BASIC|SILVER|GOLD")


class CancellationFeeRequest(BaseModel):
    locked_price_inr: float = Field(..., gt=0, description="Original locked price")
    pickup_datetime: str = Field(..., description="ISO format pickup time")
    is_no_show: bool = Field(default=False, description="Rider didn't show up")


class ImmediatePriceRequest(BaseModel):
    distance_km: float = Field(..., gt=0, description="Distance in kilometers")
    duration_min: float = Field(..., gt=0, description="Duration in minutes")
    mode: str = Field(default="private", description="private|shared")
    surge_multiplier: float = Field(default=1.0, ge=0.8, le=3.0, description="Market surge")
    is_night: bool = Field(default=False, description="Night time pricing")
    is_rain: bool = Field(default=False, description="Weather pricing")
    driver_tier: str = Field(default="BASIC", description="BASIC|SILVER|GOLD")


# Endpoints
@router.post("/pricing/cargo")
async def get_cargo_price(request: CargoPriceRequest) -> Dict[str, Any]:
    """
    Calculate cargo delivery price.
    
    Returns detailed breakdown including:
    - Base fare
    - Weight/volume/urgency multipliers
    - Additional fees (loading, stairs, proof, insurance)
    - Driver payout
    - Platform margin
    """
    try:
        result = calculate_cargo_price(
            distance_km=request.distance_km,
            duration_min=request.duration_min,
            weight_kg=request.weight_kg,
            volume_category=request.volume_category,
            fragility=request.fragility,
            urgency=request.urgency,
            declared_value_inr=request.declared_value_inr,
            loading_time_min=request.loading_time_min,
            num_floors=request.num_floors,
            num_stops=request.num_stops,
            requires_proof=request.requires_proof,
            is_return_trip=request.is_return_trip,
            surge_multiplier=request.surge_multiplier,
        )
        
        return {
            "success": True,
            "pricing_type": "cargo",
            "rider_fare_inr": result.rider_fare_inr,
            "driver_payout_inr": result.driver_payout_inr,
            "platform_margin_inr": result.platform_margin_inr,
            "breakdown": result.breakdown,
            "guardrail_triggered": result.guardrail_triggered,
            "guardrail_reason": result.guardrail_reason,
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pricing calculation failed: {str(e)}")


@router.post("/pricing/scheduled")
async def get_scheduled_price(request: ScheduledPriceRequest) -> Dict[str, Any]:
    """
    Calculate scheduled ride price with advance booking discount.
    
    Returns:
    - Locked price (with discount)
    - Max actual price (price lock guarantee)
    - Predicted surge
    - Cancellation penalty schedule
    """
    try:
        # Parse pickup datetime
        pickup_dt = datetime.fromisoformat(request.pickup_datetime.replace('Z', '+00:00'))
        
        # Validate pickup is in future
        if pickup_dt <= datetime.utcnow():
            raise HTTPException(
                status_code=400,
                detail="Pickup time must be in the future"
            )
        
        # Build pickup location
        pickup_location = None
        if request.pickup_lat is not None and request.pickup_lng is not None:
            pickup_location = {
                "lat": request.pickup_lat,
                "lng": request.pickup_lng,
            }
        
        result = calculate_scheduled_price(
            distance_km=request.distance_km,
            duration_min=request.duration_min,
            pickup_datetime=pickup_dt,
            mode=request.mode,
            pickup_location=pickup_location,
            is_night=request.is_night,
            is_rain=request.is_rain,
            driver_tier=request.driver_tier,
        )
        
        return {
            "success": True,
            "pricing_type": "scheduled",
            "locked_price_inr": result.locked_price_inr,
            "max_actual_price_inr": result.max_actual_price_inr,
            "advance_discount_percent": result.advance_discount_percent,
            "discount_amount_inr": result.discount_amount_inr,
            "predicted_surge": result.predicted_surge,
            "prediction_confidence": result.prediction_confidence,
            "cancellation_penalty_percent": result.cancellation_penalty_percent,
            "pickup_time": result.pickup_time,
            "hours_until_pickup": result.hours_until_pickup,
            "schedule_window": result.schedule_window,
            "breakdown": result.breakdown,
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pricing calculation failed: {str(e)}")


@router.post("/pricing/cancellation-fee")
async def get_cancellation_fee(request: CancellationFeeRequest) -> Dict[str, Any]:
    """
    Calculate cancellation fee for scheduled ride.
    
    Fee increases as pickup time approaches:
    - >24h: 0%
    - 12-24h: 10%
    - 6-12h: 25%
    - 2-6h: 50%
    - <2h: 75%
    - No-show: 100%
    """
    try:
        pickup_dt = datetime.fromisoformat(request.pickup_datetime.replace('Z', '+00:00'))
        
        fee, reason = calculate_cancellation_fee(
            locked_price_inr=request.locked_price_inr,
            pickup_datetime=pickup_dt,
            is_no_show=request.is_no_show,
        )
        
        return {
            "success": True,
            "cancellation_fee_inr": fee,
            "reason": reason,
            "locked_price_inr": request.locked_price_inr,
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fee calculation failed: {str(e)}")


@router.post("/pricing/immediate")
async def get_immediate_price(request: ImmediatePriceRequest) -> Dict[str, Any]:
    """
    Calculate immediate ride price (private or shared).
    
    Standard pricing with surge, environmental multipliers, and fees.
    """
    try:
        result = calculate_price(
            distance_km=request.distance_km,
            duration_min=request.duration_min,
            mode=request.mode,
            surge_multiplier=request.surge_multiplier,
            is_night=request.is_night,
            is_rain=request.is_rain,
            driver_tier=request.driver_tier,
        )
        
        return {
            "success": True,
            "pricing_type": "immediate",
            "mode": result.mode,
            "rider_fare_inr": result.rider_fare_inr,
            "driver_payout_inr": result.driver_payout_inr,
            "platform_margin_inr": result.platform_margin_inr,
            "discount_applied_inr": result.discount_applied_inr,
            "surge_applied": result.surge_applied,
            "breakdown": result.breakdown,
            "guardrail_triggered": result.guardrail_triggered,
            "guardrail_reason": result.guardrail_reason,
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pricing calculation failed: {str(e)}")


@router.get("/pricing/options")
async def get_pricing_options(
    distance_km: float,
    duration_min: float,
    pickup_datetime: Optional[str] = None,
    surge_multiplier: float = 1.0,
) -> Dict[str, Any]:
    """
    Get all pricing options for a trip (immediate private/shared, scheduled, cargo).
    
    Returns comparison of all available pricing modes.
    """
    try:
        options = {}
        
        # Immediate private
        private_result = calculate_price(
            distance_km=distance_km,
            duration_min=duration_min,
            mode="private",
            surge_multiplier=surge_multiplier,
        )
        options["immediate_private"] = {
            "fare_inr": private_result.rider_fare_inr,
            "eta_min": duration_min,
            "type": "immediate",
            "mode": "private",
        }
        
        # Immediate shared
        shared_result = calculate_price(
            distance_km=distance_km,
            duration_min=duration_min,
            mode="shared",
            surge_multiplier=surge_multiplier,
        )
        options["immediate_shared"] = {
            "fare_inr": shared_result.rider_fare_inr,
            "eta_min": duration_min,
            "type": "immediate",
            "mode": "shared",
            "savings_inr": private_result.rider_fare_inr - shared_result.rider_fare_inr,
            "potential_cashback_inr": shared_result.rider_fare_inr * 0.40,
        }
        
        # Scheduled (if pickup time provided)
        if pickup_datetime:
            pickup_dt = datetime.fromisoformat(pickup_datetime.replace('Z', '+00:00'))
            if pickup_dt > datetime.utcnow():
                scheduled_result = calculate_scheduled_price(
                    distance_km=distance_km,
                    duration_min=duration_min,
                    pickup_datetime=pickup_dt,
                    mode="private",
                )
                options["scheduled_private"] = {
                    "fare_inr": scheduled_result.locked_price_inr,
                    "max_fare_inr": scheduled_result.max_actual_price_inr,
                    "eta_min": duration_min,
                    "type": "scheduled",
                    "mode": "private",
                    "discount_percent": scheduled_result.advance_discount_percent,
                    "savings_inr": private_result.rider_fare_inr - scheduled_result.locked_price_inr,
                }
        
        return {
            "success": True,
            "distance_km": distance_km,
            "duration_min": duration_min,
            "surge_multiplier": surge_multiplier,
            "options": options,
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Options calculation failed: {str(e)}")

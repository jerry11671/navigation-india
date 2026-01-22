"""
Cancellation module with regulatory compliance and reason codes.

Implements India's aggregator guidelines for cancellation penalties.
"""

from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


# ============================================================================
# Cancellation Reason Codes
# ============================================================================

class RiderCancellationReason(str, Enum):
    """Rider cancellation reason codes."""
    MEDICAL_EMERGENCY = "MEDICAL_EMERGENCY"
    DRIVER_ASKED_CANCEL = "DRIVER_ASKED_CANCEL"
    WAIT_TIME_TOO_LONG = "WAIT_TIME_TOO_LONG"
    CHANGED_MIND = "CHANGED_MIND"
    WRONG_ADDRESS_ENTERED = "WRONG_ADDRESS_ENTERED"


class DriverCancellationReason(str, Enum):
    """Driver cancellation reason codes."""
    MEDICAL_EMERGENCY = "MEDICAL_EMERGENCY"
    VEHICLE_BREAKDOWN = "VEHICLE_BREAKDOWN"
    RIDER_NO_SHOW = "RIDER_NO_SHOW"
    LUGGAGE_TOO_LARGE = "LUGGAGE_TOO_LARGE"
    UNSAFE_LOCATION = "UNSAFE_LOCATION"


# ============================================================================
# Exemption Logic
# ============================================================================

RIDER_EXEMPT_REASONS = {
    RiderCancellationReason.MEDICAL_EMERGENCY,
    RiderCancellationReason.DRIVER_ASKED_CANCEL,
    RiderCancellationReason.WAIT_TIME_TOO_LONG,  # If ETA exceeded by 5 mins
}

DRIVER_EXEMPT_REASONS = {
    DriverCancellationReason.MEDICAL_EMERGENCY,
    DriverCancellationReason.VEHICLE_BREAKDOWN,
    DriverCancellationReason.LUGGAGE_TOO_LARGE,  # Requires photo proof
    DriverCancellationReason.UNSAFE_LOCATION,  # Flag for Supervisor review
}

# Reasons that require special handling
MEDICAL_EMERGENCY_REASONS = {
    RiderCancellationReason.MEDICAL_EMERGENCY,
    DriverCancellationReason.MEDICAL_EMERGENCY,
}

SUPERVISOR_REVIEW_REASONS = {
    DriverCancellationReason.UNSAFE_LOCATION,
    DriverCancellationReason.LUGGAGE_TOO_LARGE,
}


# ============================================================================
# Models
# ============================================================================

class CancellationRecord(BaseModel):
    """Cancellation record with reason code and metadata."""
    ride_uuid: str = Field(..., description="Ride UUID")
    actor: str = Field(..., description="Who cancelled: 'rider' or 'driver'")
    reason_code: str = Field(..., description="Cancellation reason code")
    reason_text: Optional[str] = Field(None, description="Additional reason text")
    cancelled_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    ride_fare: float = Field(..., description="Original ride fare in INR")
    ride_status_at_cancel: str = Field(..., description="Ride status when cancelled")
    driver_id: Optional[str] = Field(None, description="Driver ID if ride was booked")
    rider_id: Optional[str] = Field(None, description="Rider ID")
    wait_time_minutes: Optional[float] = Field(None, description="Wait time if applicable")
    estimated_arrival_minutes: Optional[int] = Field(None, description="ETA if applicable")
    
    class Config:
        json_schema_extra = {
            "example": {
                "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
                "actor": "rider",
                "reason_code": "CHANGED_MIND",
                "ride_fare": 250.0,
                "ride_status_at_cancel": "BOOKED"
            }
        }


class PenaltyCalculation(BaseModel):
    """Penalty calculation result."""
    is_exempt: bool = Field(..., description="Whether cancellation is exempt from penalty")
    penalty_amount: float = Field(0.0, description="Penalty amount in INR")
    penalty_capped: bool = Field(False, description="Whether penalty was capped at ₹100")
    driver_share: float = Field(0.0, description="Amount going to driver (90%)")
    rider_share: float = Field(0.0, description="Amount going to rider (90%)")
    navigate_share: float = Field(0.0, description="Navigate service fee (10%)")
    exemption_reason: Optional[str] = Field(None, description="Reason for exemption")


def calculate_penalty(cancellation: CancellationRecord) -> PenaltyCalculation:
    """
    Calculate cancellation penalty according to India's aggregator guidelines.
    
    Rules:
    - 10% of fare (capped at ₹100)
    - Rider cancels unjustified: 90% to Driver, 10% to Navigate
    - Driver cancels unjustified: 90% to Rider, 10% to Navigate
    - Medical emergencies: EXEMPT (no fee)
    - Driver asked cancel: EXEMPT (fee charged to Driver instead)
    - Wait time > 5 mins: EXEMPT (if ETA exceeded)
    
    Args:
        cancellation: Cancellation record
        
    Returns:
        Penalty calculation result
    """
    PENALTY_PERCENTAGE = 0.10  # 10%
    PENALTY_CAP = 100.0  # ₹100
    AGGREGATOR_SHARE = 0.10  # 10% to Navigate
    VICTIM_SHARE = 0.90  # 90% to victim
    
    # Check if exempt
    is_exempt = False
    exemption_reason = None
    
    if cancellation.actor == "rider":
        reason = RiderCancellationReason(cancellation.reason_code)
        
        if reason in RIDER_EXEMPT_REASONS:
            is_exempt = True
            
            if reason == RiderCancellationReason.MEDICAL_EMERGENCY:
                exemption_reason = "MEDICAL_EMERGENCY - No penalty"
            elif reason == RiderCancellationReason.DRIVER_ASKED_CANCEL:
                exemption_reason = "DRIVER_ASKED_CANCEL - Fee charged to Driver instead"
            elif reason == RiderCancellationReason.WAIT_TIME_TOO_LONG:
                # Check if ETA exceeded by 5 mins
                if (cancellation.wait_time_minutes and 
                    cancellation.estimated_arrival_minutes and
                    cancellation.wait_time_minutes > cancellation.estimated_arrival_minutes + 5):
                    exemption_reason = "WAIT_TIME_TOO_LONG - ETA exceeded by 5+ mins"
                else:
                    is_exempt = False  # Not exempt if wait time condition not met
                    
    elif cancellation.actor == "driver":
        reason = DriverCancellationReason(cancellation.reason_code)
        
        if reason in DRIVER_EXEMPT_REASONS:
            is_exempt = True
            
            if reason == DriverCancellationReason.MEDICAL_EMERGENCY:
                exemption_reason = "MEDICAL_EMERGENCY - No penalty"
            elif reason == DriverCancellationReason.VEHICLE_BREAKDOWN:
                exemption_reason = "VEHICLE_BREAKDOWN - Logged for maintenance audit"
            elif reason == DriverCancellationReason.RIDER_NO_SHOW:
                # Check if 5 min wait time exceeded
                if cancellation.wait_time_minutes and cancellation.wait_time_minutes >= 5:
                    exemption_reason = None  # Not exempt - penalty to rider
                    is_exempt = False
                else:
                    exemption_reason = "RIDER_NO_SHOW - Wait time < 5 mins, exempt"
            elif reason == DriverCancellationReason.LUGGAGE_TOO_LARGE:
                exemption_reason = "LUGGAGE_TOO_LARGE - Requires photo proof"
            elif reason == DriverCancellationReason.UNSAFE_LOCATION:
                exemption_reason = "UNSAFE_LOCATION - Flagged for Supervisor review"
    
    if is_exempt:
        return PenaltyCalculation(
            is_exempt=True,
            penalty_amount=0.0,
            exemption_reason=exemption_reason
        )
    
    # Calculate penalty (10% of fare, capped at ₹100)
    penalty_amount = min(cancellation.ride_fare * PENALTY_PERCENTAGE, PENALTY_CAP)
    penalty_capped = penalty_amount >= PENALTY_CAP
    
    # Calculate shares
    navigate_share = penalty_amount * AGGREGATOR_SHARE
    
    if cancellation.actor == "rider":
        # Rider cancels: 90% to Driver, 10% to Navigate
        driver_share = penalty_amount * VICTIM_SHARE
        rider_share = 0.0
    else:
        # Driver cancels: 90% to Rider, 10% to Navigate
        driver_share = 0.0
        rider_share = penalty_amount * VICTIM_SHARE
    
    return PenaltyCalculation(
        is_exempt=False,
        penalty_amount=round(penalty_amount, 2),
        penalty_capped=penalty_capped,
        driver_share=round(driver_share, 2),
        rider_share=round(rider_share, 2),
        navigate_share=round(navigate_share, 2),
        exemption_reason=None
    )


def generate_idempotency_key(ride_uuid: str, event: str, actor: str) -> str:
    """
    Generate idempotency key for financial transactions.
    
    Format: {RideID}_{Event}_{Actor}
    
    Args:
        ride_uuid: Ride UUID
        event: Event type (e.g., 'CANCELLATION_PENALTY')
        actor: Actor (e.g., 'rider' or 'driver')
        
    Returns:
        Idempotency key string
    """
    return f"{ride_uuid}_{event}_{actor}"


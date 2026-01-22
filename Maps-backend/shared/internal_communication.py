"""
Stateless Communication - Versioned InternalRequest schemas.

Agents communicate via strictly versioned schemas. Do not pass complex objects;
pass IDs and primitive data to allow agents to fetch what they need independently.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class RequestVersion(str, Enum):
    """Internal request schema version."""
    V1 = "v1"


class InternalRequest(BaseModel):
    """
    Base class for internal agent-to-agent requests.
    
    All internal requests must be versioned and stateless.
    """
    version: RequestVersion = Field(default=RequestVersion.V1, description="Request schema version")
    request_id: str = Field(..., description="Correlation ID for tracing")
    from_agent: str = Field(..., description="Source agent name")
    to_agent: str = Field(..., description="Target agent name")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Request timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class RideCancelledEvent(InternalRequest):
    """Ride cancelled event (for outbox pattern)."""
    event_type: str = Field(default="RideCancelled", description="Event type")
    ride_uuid: str = Field(..., description="Ride UUID")
    cancelled_by: str = Field(..., description="Who cancelled (rider/driver)")
    reason_code: str = Field(..., description="Cancellation reason code")
    cancelled_at: str = Field(..., description="Cancellation timestamp")
    ride_status_at_cancel: str = Field(..., description="Ride status when cancelled")
    ride_fare: float = Field(default=0.0, description="Ride fare at cancellation")


class ArchiveRideRequest(InternalRequest):
    """Request to archive a ride (stateless - only IDs)."""
    request_type: str = Field(default="ArchiveRide", description="Request type")
    ride_uuid: str = Field(..., description="Ride UUID to archive")
    # Do not pass full Ride object - archivist fetches it independently


class CalculatePenaltyRequest(InternalRequest):
    """Request to calculate cancellation penalty (stateless)."""
    request_type: str = Field(default="CalculatePenalty", description="Request type")
    ride_uuid: str = Field(..., description="Ride UUID")
    cancellation_reason: str = Field(..., description="Cancellation reason code")
    ride_fare: float = Field(..., description="Ride fare")
    # Treasurer fetches ride details independently


class ProcessPaymentRequest(InternalRequest):
    """Request to process payment (stateless)."""
    request_type: str = Field(default="ProcessPayment", description="Request type")
    ride_uuid: str = Field(..., description="Ride UUID")
    amount: float = Field(..., description="Payment amount")
    currency: str = Field(default="INR", description="Currency")
    # Treasurer fetches ride and payment details independently


def create_internal_request(
    from_agent: str,
    to_agent: str,
    request_type: str,
    request_id: Optional[str] = None,
    **kwargs
) -> InternalRequest:
    """
    Create an internal request with proper versioning.
    
    Args:
        from_agent: Source agent name
        to_agent: Target agent name
        request_type: Type of request
        request_id: Optional request ID (generated if not provided)
        **kwargs: Additional request-specific fields
        
    Returns:
        InternalRequest instance
    """
    from shared.logger import generate_request_id
    
    if not request_id:
        request_id = generate_request_id()
    
    # Map request types to classes
    request_classes = {
        "RideCancelled": RideCancelledEvent,
        "ArchiveRide": ArchiveRideRequest,
        "CalculatePenalty": CalculatePenaltyRequest,
        "ProcessPayment": ProcessPaymentRequest,
    }
    
    request_class = request_classes.get(request_type, InternalRequest)
    
    return request_class(
        request_id=request_id,
        from_agent=from_agent,
        to_agent=to_agent,
        **kwargs
    )

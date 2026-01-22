"""
Resilience Packet and Fail-Fast Response Utilities.

Implements BAU (Business As Usual) fail-safe responses.
"""

import uuid
from typing import Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field

from shared.logger import log_bau_break as _log_bau_break


class ResilienceStatus(Enum):
    """Resilience packet status values."""
    FAIL_SAFE = "FAIL_SAFE"
    DEGRADED = "DEGRADED"
    HEALTHY = "HEALTHY"


class ResiliencePacket(BaseModel):
    """
    Standard fail-safe response packet for BAU breaks.
    
    Returned when an agent must stop processing to protect data integrity.
    """
    status: str = Field(
        ...,
        description="Status: FAIL_SAFE (stopped), DEGRADED (limited), HEALTHY (normal)",
        example="FAIL_SAFE"
    )
    error_code: str = Field(
        ...,
        description="Error code for client handling",
        example="NAV_BAU_BREAK"
    )
    message: str = Field(
        ...,
        description="User-friendly message explaining the situation",
        example="We've paused this process to protect your data."
    )
    action_item: str = Field(
        ...,
        description="What the user should do next",
        example="Please wait 2 minutes or return to Home."
    )
    internal_ref: str = Field(
        ...,
        description="Trace ID for internal debugging",
        example="TRACE_ID_123"
    )
    service: Optional[str] = Field(
        None,
        description="Service name that triggered the fail-safe",
        example="matchmaker"
    )
    dependency: Optional[str] = Field(
        None,
        description="Dependency that failed (e.g., redis, razorpay)",
        example="redis"
    )


def generate_trace_id() -> str:
    """
    Generate a unique trace ID for request tracking.
    
    Returns:
        Trace ID string
    """
    return f"TRACE_{uuid.uuid4().hex[:16].upper()}"


def create_fail_safe_response(
    error_code: str,
    message: str,
    action_item: str,
    trace_id: Optional[str] = None,
    service: Optional[str] = None,
    dependency: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a fail-safe resilience packet.
    
    Args:
        error_code: Error code (e.g., "NAV_BAU_BREAK")
        message: User-friendly message
        action_item: What user should do
        trace_id: Trace ID (generated if not provided)
        service: Service name
        dependency: Failed dependency name
        
    Returns:
        Resilience packet dict
    """
    if not trace_id:
        trace_id = generate_trace_id()
    
    return ResiliencePacket(
        status=ResilienceStatus.FAIL_SAFE.value,
        error_code=error_code,
        message=message,
        action_item=action_item,
        internal_ref=trace_id,
        service=service,
        dependency=dependency
    ).dict()


def create_degraded_response(
    error_code: str,
    message: str,
    action_item: str,
    trace_id: Optional[str] = None,
    service: Optional[str] = None,
    dependency: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a degraded mode resilience packet.
    
    Args:
        error_code: Error code
        message: User-friendly message
        action_item: What user should do
        trace_id: Trace ID (generated if not provided)
        service: Service name
        dependency: Failed dependency name
        
    Returns:
        Resilience packet dict
    """
    if not trace_id:
        trace_id = generate_trace_id()
    
    return ResiliencePacket(
        status=ResilienceStatus.DEGRADED.value,
        error_code=error_code,
        message=message,
        action_item=action_item,
        internal_ref=trace_id,
        service=service,
        dependency=dependency
    ).dict()


# Error code constants
class ErrorCodes:
    """Standard error codes for BAU breaks."""
    NAV_BAU_BREAK = "NAV_BAU_BREAK"  # General BAU break
    NAV_REDIS_DOWN = "NAV_REDIS_DOWN"  # Redis unavailable
    NAV_RAZORPAY_DOWN = "NAV_RAZORPAY_DOWN"  # Razorpay unavailable
    NAV_ZOHO_DOWN = "NAV_ZOHO_DOWN"  # Zoho Books unavailable
    NAV_COMPLIANCE_BLOCK = "NAV_COMPLIANCE_BLOCK"  # Compliance violation
    NAV_PROMO_FAIL = "NAV_PROMO_FAIL"  # Promotion logic failure
    NAV_RADIUS_BREACH = "NAV_RADIUS_BREACH"  # 3km radius violation
    NAV_WORK_LIMIT = "NAV_WORK_LIMIT"  # 12-hour work limit exceeded
    NAV_FINANCIAL_FAIL = "NAV_FINANCIAL_FAIL"  # Financial processing failure


def log_bau_break(
    error_code: str,
    message: str,
    service: Optional[str] = None,
    dependency: Optional[str] = None,
    trace_id: Optional[str] = None,
) -> None:
    _log_bau_break(
        error_code=error_code,
        message=message,
        service=service,
        dependency=dependency,
        trace_id=trace_id,
    )


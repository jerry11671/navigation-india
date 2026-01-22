"""
Financial Configuration Management Endpoints.

Provides UI for managing Safety Fee and Commission settings.
"""

from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from domain.financial_entities import (
    SafetyFeeConfig, CommissionConfig, FinancialConfig,
    VehicleType, FinancialConfigChangeLog
)
from shared.fee_controller import FeeController
from shared.logger import logger
from shared.resilience import generate_trace_id


# Create router for financial config endpoints
financial_config_router = APIRouter(prefix="/financial-config", tags=["💰 Financial Engine"])


class SafetyFeeUpdate(BaseModel):
    """Safety fee configuration update request."""
    default_safety_fee: float = Field(..., ge=0, description="Default safety fee per ride")
    min_safety_fee: float = Field(..., ge=0, description="Minimum safety fee (fallback)")
    max_safety_fee: float = Field(..., ge=0, description="Maximum safety fee (cap)")
    reason: Optional[str] = Field(None, description="Reason for change")


class CommissionUpdate(BaseModel):
    """Commission configuration update request."""
    vehicle_rates: Dict[str, float] = Field(
        ...,
        description="Commission percentage by vehicle type",
        example={"SUV": 15.0, "SEDAN": 10.0, "HATCHBACK": 8.0}
    )
    insurance_override_enabled: bool = Field(
        True,
        description="Enable 0% commission for insurance compliance"
    )
    standard_commission: float = Field(
        10.0,
        ge=0,
        le=100,
        description="Standard commission if vehicle type not found"
    )
    reason: Optional[str] = Field(None, description="Reason for change")


@financial_config_router.get(
    "/",
    summary="Get Financial Configuration",
    description="""
    Get current financial configuration (Safety Fee and Commission settings).
    
    **Access**: Admin only
    """
)
async def get_financial_config(
    fee_controller: FeeController
) -> Dict[str, Any]:
    """
    Get current financial configuration.
    
    Returns:
        Current financial configuration
    """
    config = fee_controller.get_financial_config()
    return config.dict()


@financial_config_router.put(
    "/safety-fee",
    summary="Update Safety Fee Configuration",
    description="""
    Update safety fee configuration with guardrails.
    
    **Validation**: Ensures min <= default <= max
    **Audit**: All changes logged with AdminID and timestamp
    
    **Access**: Admin only
    """
)
async def update_safety_fee(
    update: SafetyFeeUpdate,
    admin_id: str,  # In production, get from auth token
    fee_controller: FeeController
) -> Dict[str, Any]:
    """
    Update safety fee configuration.
    
    Args:
        update: Safety fee configuration update
        admin_id: Admin ID making the change
        fee_controller: Fee controller instance
        
    Returns:
        Updated configuration
    """
    trace_id = generate_trace_id()
    
    # Validate
    safety_fee_config = SafetyFeeConfig(
        default_safety_fee=update.default_safety_fee,
        min_safety_fee=update.min_safety_fee,
        max_safety_fee=update.max_safety_fee
    )
    
    if not safety_fee_config.validate():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid safety fee configuration: min <= default <= max required"
        )
    
    # Update via fee controller
    updated_config = fee_controller.update_financial_config(
        admin_id=admin_id,
        safety_fee=safety_fee_config,
        reason=update.reason
    )
    
    logger.info(
        f"Safety fee config updated by {admin_id} "
        f"(default: ₹{update.default_safety_fee}, "
        f"min: ₹{update.min_safety_fee}, "
        f"max: ₹{update.max_safety_fee}) "
        f"(trace_id: {trace_id})"
    )
    
    return {
        "status": "updated",
        "config": updated_config.dict(),
        "trace_id": trace_id
    }


@financial_config_router.put(
    "/commission",
    summary="Update Commission Configuration",
    description="""
    Update commission configuration (vehicle-based rates and insurance override).
    
    **Audit**: All changes logged with AdminID and timestamp
    
    **Access**: Admin only
    """
)
async def update_commission(
    update: CommissionUpdate,
    admin_id: str,  # In production, get from auth token
    fee_controller: FeeController
) -> Dict[str, Any]:
    """
    Update commission configuration.
    
    Args:
        update: Commission configuration update
        admin_id: Admin ID making the change
        fee_controller: Fee controller instance
        
    Returns:
        Updated configuration
    """
    trace_id = generate_trace_id()
    
    # Convert vehicle rates to VehicleType enum
    vehicle_rates = {}
    for vehicle_str, rate in update.vehicle_rates.items():
        try:
            vehicle_type = VehicleType(vehicle_str.upper())
            vehicle_rates[vehicle_type] = rate
        except ValueError:
            logger.warning(f"Unknown vehicle type {vehicle_str}, skipping")
    
    commission_config = CommissionConfig(
        vehicle_rates=vehicle_rates,
        insurance_override_enabled=update.insurance_override_enabled,
        standard_commission=update.standard_commission
    )
    
    # Update via fee controller
    updated_config = fee_controller.update_financial_config(
        admin_id=admin_id,
        commission=commission_config,
        reason=update.reason
    )
    
    logger.info(
        f"Commission config updated by {admin_id} "
        f"(trace_id: {trace_id})"
    )
    
    return {
        "status": "updated",
        "config": updated_config.dict(),
        "trace_id": trace_id
    }


@financial_config_router.get(
    "/change-log",
    summary="Get Configuration Change Log",
    description="""
    Get audit log of all financial configuration changes.
    
    **Access**: Admin only
    """
)
async def get_change_log(
    fee_controller: FeeController,
    limit: int = 100
) -> Dict[str, Any]:
    """
    Get configuration change log.
    
    Args:
        fee_controller: Fee controller instance
        limit: Maximum number of entries to return
        
    Returns:
        Change log entries
    """
    # In production, would fetch from repository
    # For now, return empty list
    return {
        "changes": [],
        "total": 0,
        "limit": limit
    }


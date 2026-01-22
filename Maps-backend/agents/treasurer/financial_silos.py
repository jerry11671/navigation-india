"""
Financial Silos and Master Vault Implementation.

Creates separate financial views for Rider, Driver, and Navigate (Master Vault).
"""

from typing import Dict, Any, Optional
from datetime import datetime

from domain.financial_entities import (
    RiderFinancialSilo, DriverFinancialSilo, MasterVaultRecord,
    VehicleType, InsuranceStatus, CommissionType
)
from shared.fee_controller import FeeController
from shared.logger import logger
from shared.resilience import generate_trace_id


def create_financial_silos(
    ride_uuid: str,
    rider_id: str,
    driver_id: str,
    base_fare: float,
    surge_multiplier: float,
    vehicle_type: VehicleType,
    insurance_status: InsuranceStatus,
    health_insurance_valid: bool,
    term_insurance_valid: bool,
    compliance_snapshot: Dict[str, Any],
    fee_controller: FeeController,
    trace_id: Optional[str] = None,
    winning_bid_amount: Optional[float] = None
) -> tuple[RiderFinancialSilo, DriverFinancialSilo, MasterVaultRecord]:
    """
    Create financial silos and master vault record.
    
    Implements triple-silo privacy policy:
    - Rider View: Blind to Driver & Margin
    - Driver View: Blind to Rider & Commission %
    - Master Vault: Full Absolute Truth (Navigate only)
    
    Args:
        ride_uuid: Ride UUID
        rider_id: Rider ID
        driver_id: Driver ID
        base_fare: Base fare amount
        surge_multiplier: Surge multiplier applied
        vehicle_type: Vehicle type
        insurance_status: Insurance compliance status
        health_insurance_valid: Health insurance valid
        term_insurance_valid: Term insurance valid
        compliance_snapshot: Digital proof of insurance validity
        fee_controller: Fee controller instance
        trace_id: Trace ID for logging
        
    Returns:
        Tuple of (rider_silo, driver_silo, master_vault)
    """
    if not trace_id:
        trace_id = generate_trace_id()
    
    # Calculate surge amount
    surge_amount = base_fare * (surge_multiplier - 1.0) if surge_multiplier > 1.0 else 0.0
    fare_with_surge = base_fare + surge_amount
    
    # Calculate safety fee
    safety_fee, safety_fee_config = fee_controller.calculate_safety_fee(
        base_fare,
        trace_id
    )
    
    # Calculate GST (18% on fare + safety fee)
    gst_rate = 0.18
    gst = (fare_with_surge + safety_fee) * gst_rate
    
    # Total paid by rider (all inclusive)
    rider_total_paid = fare_with_surge + safety_fee + gst
    
    # Driver gross earnings (before commission)
    driver_gross_earnings = fare_with_surge
    if winning_bid_amount is not None:
        try:
            driver_gross_earnings = float(winning_bid_amount)
        except (TypeError, ValueError):
            logger.warning(
                f"Invalid winning_bid_amount={winning_bid_amount}, defaulting driver_gross_earnings to fare_with_surge "
                f"(trace_id: {trace_id})"
            )
            driver_gross_earnings = fare_with_surge
    
    # Calculate commission
    commission_pct, commission_amount, commission_type, commission_config = (
        fee_controller.calculate_commission(
            driver_gross_earnings,
            vehicle_type,
            insurance_status,
            trace_id
        )
    )
    
    # Driver net earnings (after commission)
    driver_net_earnings = driver_gross_earnings - commission_amount
    
    # Navigate revenue
    navigate_commission = commission_amount
    navigate_total_revenue = navigate_commission + safety_fee
    margin_gap = rider_total_paid - driver_net_earnings
    
    # Create Rider Silo (Blind to Driver & Margin)
    rider_silo = RiderFinancialSilo(
        ride_uuid=ride_uuid,
        rider_id=rider_id,
        total_fare=fare_with_surge,
        safety_fee=safety_fee,
        gst=gst,
        total_paid=rider_total_paid
    )
    
    # Create Driver Silo (Blind to Rider & Commission %)
    driver_silo = DriverFinancialSilo(
        ride_uuid=ride_uuid,
        driver_id=driver_id,
        your_earnings=driver_net_earnings,
        adjustment_label=None,
        incentive_message=(
            "Insurance Compliance Benefit: You earned the maximum possible for this trip!"
            if commission_pct == 0.0
            else None
        )
    )
    
    # Create Master Vault (Full Absolute Truth)
    master_vault = MasterVaultRecord(
        ride_uuid=ride_uuid,
        driver_id=driver_id,
        rider_id=rider_id,
        rider_total_paid=rider_total_paid,
        base_fare=base_fare,
        surge_multiplier=surge_multiplier,
        surge_amount=surge_amount,
        safety_fee=safety_fee,
        gst=gst,
        driver_net_earnings=driver_net_earnings,
        driver_gross_earnings=driver_gross_earnings,
        commission_deduction=commission_amount,
        commission_percentage=commission_pct,  # Exact percentage (e.g., 10%, 15%, 0%)
        commission_type=commission_type,
        navigate_commission=navigate_commission,
        navigate_total_revenue=navigate_total_revenue,
        margin_gap=margin_gap,
        vehicle_type=vehicle_type,
        insurance_status=insurance_status,
        health_insurance_valid=health_insurance_valid,
        term_insurance_valid=term_insurance_valid,
        compliance_snapshot=compliance_snapshot,
        safety_fee_config=safety_fee_config,
        commission_config=commission_config,
        created_by="system",
        audit_signature=f"AUDIT_{trace_id}"
    )
    
    logger.info(
        f"Financial silos created for ride {ride_uuid} "
        f"(Rider: ₹{rider_total_paid:.2f}, Driver: ₹{driver_net_earnings:.2f}, "
        f"Commission: {commission_pct}%) (trace_id: {trace_id})"
    )
    
    return rider_silo, driver_silo, master_vault


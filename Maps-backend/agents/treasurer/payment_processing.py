"""
Payment Processing with Financial Silos.

Processes payments and creates financial silos + master vault records.
"""

from typing import Dict, Any, Optional
from datetime import datetime

from domain.financial_entities import VehicleType, InsuranceStatus
from agents.treasurer.financial_silos import create_financial_silos
from shared.fee_controller import FeeController
from shared.pdf_generator import PDFGenerator
from shared.logger import logger
from shared.resilience import generate_trace_id


async def process_payment_with_silos(
    payment_data: Dict[str, Any],
    ride_data: Dict[str, Any],
    fee_controller: FeeController,
    pdf_generator: PDFGenerator,
    repo,
    trace_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Process payment and create financial silos + master vault.
    
    Args:
        payment_data: Payment information from Razorpay
        ride_data: Ride information
        fee_controller: Fee controller instance
        pdf_generator: PDF generator instance
        repo: Repository adapter
        trace_id: Trace ID for logging
        
    Returns:
        Processing result with silo IDs
    """
    if not trace_id:
        trace_id = generate_trace_id()
    
    ride_uuid = ride_data.get("ride_uuid", "")
    rider_id = ride_data.get("rider_id", "")
    driver_id = ride_data.get("driver_id", "")
    base_fare = float(ride_data.get("price", 0))
    surge_multiplier = float(ride_data.get("surge_multiplier", 1.0))

    winning_bid_amount = ride_data.get("bid_price")
    if winning_bid_amount in (None, ""):
        winning_bid_amount = payment_data.get("amount")
    
    # Get vehicle type (from driver data or ride data)
    vehicle_type_str = ride_data.get("vehicle_type", "SEDAN")
    try:
        vehicle_type = VehicleType(vehicle_type_str.upper())
    except ValueError:
        vehicle_type = VehicleType.SEDAN
        logger.warning(f"Unknown vehicle type {vehicle_type_str}, defaulting to SEDAN")
    
    # Get insurance status (from compliance check)
    # In production, this would come from compliance-audit agent
    insurance_status_str = ride_data.get("insurance_status", "TIMEOUT")
    try:
        insurance_status = InsuranceStatus(insurance_status_str.upper())
    except ValueError:
        insurance_status = InsuranceStatus.TIMEOUT
        logger.warning(f"Unknown insurance status {insurance_status_str}, defaulting to TIMEOUT")
    
    health_insurance_valid = ride_data.get("health_insurance_valid", False)
    term_insurance_valid = ride_data.get("term_insurance_valid", False)
    
    # Compliance snapshot (digital proof)
    compliance_snapshot = {
        "health_insurance_valid": health_insurance_valid,
        "term_insurance_valid": term_insurance_valid,
        "checked_at": datetime.utcnow().isoformat(),
        "status": insurance_status.value,
        "driver_id": driver_id
    }
    
    # Create financial silos
    rider_silo, driver_silo, master_vault = create_financial_silos(
        ride_uuid=ride_uuid,
        rider_id=rider_id,
        driver_id=driver_id,
        base_fare=base_fare,
        surge_multiplier=surge_multiplier,
        vehicle_type=vehicle_type,
        insurance_status=insurance_status,
        health_insurance_valid=health_insurance_valid,
        term_insurance_valid=term_insurance_valid,
        compliance_snapshot=compliance_snapshot,
        fee_controller=fee_controller,
        trace_id=trace_id,
        winning_bid_amount=winning_bid_amount
    )
    
    # Store silos in repository
    try:
        # Rider silo
        repo.set_key(
            f"financial_silo:rider:{ride_uuid}",
            rider_silo.dict(),
            ttl=86400 * 365  # Keep for 1 year
        )
        
        # Driver silo
        repo.set_key(
            f"financial_silo:driver:{ride_uuid}",
            driver_silo.dict(),
            ttl=86400 * 365
        )
        
        # Master vault (permanent record)
        repo.set_key(
            f"master_vault:{ride_uuid}",
            master_vault.dict(),
            ttl=None  # Permanent
        )
        
        logger.info(f"Financial silos stored for ride {ride_uuid} (trace_id: {trace_id})")
        
    except Exception as e:
        logger.error(f"Failed to store financial silos: {e}")
        raise
    
    # Generate PDFs
    try:
        rider_pdf = pdf_generator.generate_rider_pdf(rider_silo, ride_data)
        driver_pdf = pdf_generator.generate_driver_pdf(driver_silo, ride_data)
        master_pdf = pdf_generator.generate_master_pdf(master_vault, ride_data)
        
        # Store PDFs (in production, would use storage adapter)
        # For now, store references
        repo.set_key(
            f"pdf:rider:{ride_uuid}",
            {"generated_at": datetime.utcnow().isoformat(), "size": len(rider_pdf)},
            ttl=86400 * 365
        )
        repo.set_key(
            f"pdf:driver:{ride_uuid}",
            {"generated_at": datetime.utcnow().isoformat(), "size": len(driver_pdf)},
            ttl=86400 * 365
        )
        repo.set_key(
            f"pdf:master:{ride_uuid}",
            {"generated_at": datetime.utcnow().isoformat(), "size": len(master_pdf)},
            ttl=None  # Permanent
        )
        
        logger.info(f"PDFs generated for ride {ride_uuid} (trace_id: {trace_id})")
        
    except Exception as e:
        logger.error(f"Failed to generate PDFs: {e}")
        # Don't fail payment processing if PDF generation fails
    
    return {
        "ride_uuid": ride_uuid,
        "rider_silo_id": f"financial_silo:rider:{ride_uuid}",
        "driver_silo_id": f"financial_silo:driver:{ride_uuid}",
        "master_vault_id": f"master_vault:{ride_uuid}",
        "trace_id": trace_id
    }


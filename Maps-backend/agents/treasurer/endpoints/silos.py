"""
Treasurer API Endpoints for Financial Silos.

Provides endpoints for retrieving Rider and Driver financial views.
"""

import json
import os
from functools import lru_cache
from typing import Dict, Any, Optional

from fastapi import APIRouter, HTTPException, status, Header, Depends
from pydantic import BaseModel

from adapters.repositories.redis_repo import RedisRepository
from domain.financial_entities import RiderFinancialSilo, DriverFinancialSilo, MasterVaultRecord
from shared.logger import logger
from shared.pdf_generator import PDFGenerator
from shared.resilience import generate_trace_id


financial_silos_router = APIRouter(tags=["💰 Financial Engine"])


@lru_cache(maxsize=1)
def get_financial_repo() -> RedisRepository:
    return RedisRepository(service_name=os.getenv("SERVICE_NAME", "treasurer"))


@lru_cache(maxsize=1)
def get_pdf_generator() -> PDFGenerator:
    return PDFGenerator()


def _expect_dict(value: Any, redis_key: str, trace_id: str) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value

    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("{"):
            try:
                parsed = json.loads(value)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass

    logger.error(f"Invalid financial silo format in Redis for key={redis_key} (trace_id: {trace_id})")
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Invalid financial view format"
    )


@financial_silos_router.get(
    "/rider/{ride_uuid}",
    summary="Get Rider Financial View",
    description="""
    Get financial view for rider (Blind to Driver & Margin).
    
    Shows only:
    - Total Fare
    - Safety Fee
    - GST
    - Total Paid
    
    **Hidden from Rider**:
    - Driver's net earnings
    - Navigate's commission %
    - 0% driver incentives
    
    **Access**: Rider only (validated via auth token)
    """
)
async def get_rider_financial_view(
    ride_uuid: str,
    user_id: str = Header(..., alias="X-User-ID"),  # In production, from auth token
    user_type: str = Header(..., alias="X-User-Type"),  # Should be "RIDER"
    repo: RedisRepository = Depends(get_financial_repo)
) -> Dict[str, Any]:
    """
    Get rider financial silo.
    
    Args:
        ride_uuid: Ride UUID
        user_id: User ID (must be rider)
        user_type: User type (must be RIDER)
        repo: Repository adapter
        
    Returns:
        Rider financial silo
    """
    trace_id = generate_trace_id()
    
    if user_type != "RIDER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Rider view only"
        )
    
    try:
        redis_key = f"financial_silo:rider:{ride_uuid}"
        silo_data_raw = repo.get_key(redis_key)
        
        if silo_data_raw is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Rider financial view not found"
            )

        silo_data = _expect_dict(silo_data_raw, redis_key, trace_id)
        
        # Verify user owns this ride
        if silo_data.get("rider_id") != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Not your ride"
            )
        
        return {
            "ride_uuid": ride_uuid,
            "total_fare": silo_data.get("total_fare"),
            "safety_fee": silo_data.get("safety_fee"),
            "gst": silo_data.get("gst"),
            "total_paid": silo_data.get("total_paid")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get rider financial view: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve financial view"
        )


@financial_silos_router.get(
    "/driver/{ride_uuid}",
    summary="Get Driver Financial View",
    description="""
    Get financial view for driver (Blind to Rider & Commission %).
    
    Shows only:
    - Your Earnings (Net amount in INR)
    - Adjustment labels (if any)
    - 0% Commission Benefit Message (if applicable)
    
    **Hidden from Driver**:
    - Rider's total payment
    - Safety Fee amount
    - Actual Commission Percentage
    
    **Access**: Driver only (validated via auth token)
    """
)
async def get_driver_financial_view(
    ride_uuid: str,
    user_id: str = Header(..., alias="X-User-ID"),  # In production, from auth token
    user_type: str = Header(..., alias="X-User-Type"),  # Should be "DRIVER"
    repo: RedisRepository = Depends(get_financial_repo)
) -> Dict[str, Any]:
    """
    Get driver financial silo.
    
    Args:
        ride_uuid: Ride UUID
        user_id: User ID (must be driver)
        user_type: User type (must be DRIVER)
        repo: Repository adapter
        
    Returns:
        Driver financial silo
    """
    trace_id = generate_trace_id()
    
    if user_type != "DRIVER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Driver view only"
        )
    
    try:
        redis_key = f"financial_silo:driver:{ride_uuid}"
        silo_data_raw = repo.get_key(redis_key)
        
        if silo_data_raw is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Driver financial view not found"
            )

        silo_data = _expect_dict(silo_data_raw, redis_key, trace_id)
        
        # Verify user owns this ride
        if silo_data.get("driver_id") != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Not your ride"
            )
        
        response = {
            "ride_uuid": ride_uuid,
            "your_earnings": silo_data.get("your_earnings")
        }
        
        if silo_data.get("adjustment_label"):
            response["adjustment_label"] = silo_data.get("adjustment_label")
        
        if silo_data.get("incentive_message"):
            response["incentive_message"] = silo_data.get("incentive_message")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get driver financial view: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve financial view"
        )


@financial_silos_router.get(
    "/master/{ride_uuid}",
    summary="Get Master Vault Record (Internal Only)",
    description="""
    Get master vault record with full absolute truth (Navigate Internal Only).
    
    Shows complete financial reconciliation:
    - Total Paid by Rider (all inclusive)
    - Total Earned by Driver (Net)
    - Exact Commission Percentage
    - Safety Fee amount
    - Navigate Revenue (Margin Gap)
    - Compliance Snapshot
    
    **Access**: Navigate Admin only
    """
)
async def get_master_vault(
    ride_uuid: str,
    admin_id: str = Header(..., alias="X-Admin-ID"),  # In production, from auth token
    repo: RedisRepository = Depends(get_financial_repo)
) -> Dict[str, Any]:
    """
    Get master vault record.
    
    Args:
        ride_uuid: Ride UUID
        admin_id: Admin ID
        repo: Repository adapter
        
    Returns:
        Master vault record
    """
    trace_id = generate_trace_id()
    
    try:
        redis_key = f"master_vault:{ride_uuid}"
        vault_data_raw = repo.get_key(redis_key)
        
        if vault_data_raw is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Master vault record not found"
            )

        vault_data = _expect_dict(vault_data_raw, redis_key, trace_id)
        
        logger.info(f"Master vault accessed by {admin_id} for ride {ride_uuid} (trace_id: {trace_id})")
        
        return vault_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get master vault: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve master vault record"
        )


@financial_silos_router.get(
    "/rider/{ride_uuid}/pdf",
    summary="Download Rider PDF Receipt",
    description="""
    Download PDF receipt for rider (shows only rider payment details).
    
    **Access**: Rider only
    """
)
async def download_rider_pdf(
    ride_uuid: str,
    user_id: str = Header(..., alias="X-User-ID"),
    user_type: str = Header(..., alias="X-User-Type"),
    pdf_generator: PDFGenerator = Depends(get_pdf_generator),
    repo: RedisRepository = Depends(get_financial_repo)
):
    """Download rider PDF receipt."""
    from fastapi.responses import Response
    
    if user_type != "RIDER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Rider view only"
        )
    
    try:
        redis_key = f"financial_silo:rider:{ride_uuid}"
        silo_data_raw = repo.get_key(redis_key)
        if silo_data_raw is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Rider financial view not found"
            )

        silo_data = _expect_dict(silo_data_raw, redis_key, generate_trace_id())
        
        if not silo_data or silo_data.get("rider_id") != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Rider financial view not found"
            )
        
        rider_silo = RiderFinancialSilo(**silo_data)
        
        pdf_bytes = pdf_generator.generate_rider_pdf(rider_silo, {})
        
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=ride_receipt_{ride_uuid}.pdf"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate rider PDF: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate PDF"
        )


@financial_silos_router.get(
    "/driver/{ride_uuid}/pdf",
    summary="Download Driver PDF Statement",
    description="""
    Download PDF earnings statement for driver (shows only net earnings).
    
    **Access**: Driver only
    """
)
async def download_driver_pdf(
    ride_uuid: str,
    user_id: str = Header(..., alias="X-User-ID"),
    user_type: str = Header(..., alias="X-User-Type"),
    pdf_generator: PDFGenerator = Depends(get_pdf_generator),
    repo: RedisRepository = Depends(get_financial_repo)
):
    """Download driver PDF statement."""
    from fastapi.responses import Response
    
    if user_type != "DRIVER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Driver view only"
        )
    
    try:
        redis_key = f"financial_silo:driver:{ride_uuid}"
        silo_data_raw = repo.get_key(redis_key)
        if silo_data_raw is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Driver financial view not found"
            )

        silo_data = _expect_dict(silo_data_raw, redis_key, generate_trace_id())
        
        if not silo_data or silo_data.get("driver_id") != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Driver financial view not found"
            )
        
        driver_silo = DriverFinancialSilo(**silo_data)
        
        pdf_bytes = pdf_generator.generate_driver_pdf(driver_silo, {})
        
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=earnings_statement_{ride_uuid}.pdf"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate driver PDF: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate PDF"
        )


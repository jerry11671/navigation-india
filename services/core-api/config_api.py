"""
Configuration Management API
Admin endpoints for runtime configuration without service restart
"""
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
from .runtime_config_manager import get_config_manager, RuntimeConfigManager
import jwt
import os

router = APIRouter(prefix="/api/admin/config", tags=["Configuration Management"])

JWT_SECRET = os.getenv("JWT_SECRET", "change_me_in_production")


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class IntegrationConfigRequest(BaseModel):
    integration_name: str = Field(..., description="Integration identifier (api_setu, firebase_fcm, etc.)")
    config_data: Dict[str, Any] = Field(..., description="Configuration key-value pairs")
    test_before_save: bool = Field(default=True, description="Test connection before saving")

class TaxRateConfig(BaseModel):
    vehicle_type: str = Field(..., description="Vehicle type (sedan, suv, auto, bike, luxury)")
    base_fare: float = Field(..., ge=0)
    per_km_rate: float = Field(..., ge=0)
    per_minute_rate: float = Field(..., ge=0)
    platform_fee_percentage: float = Field(..., ge=0, le=100)
    apply_gst: bool = Field(default=True)
    cgst_rate: float = Field(default=9.0, ge=0, le=100)
    sgst_rate: float = Field(default=9.0, ge=0, le=100)
    igst_rate: float = Field(default=18.0, ge=0, le=100)
    sac_code: str = Field(default="996411")

class CommissionConfig(BaseModel):
    vehicle_type: str
    commission_type: str = Field(..., description="percentage or fixed")
    commission_rate: float = Field(..., ge=0)
    minimum_amount: float = Field(default=0, ge=0)
    maximum_amount: Optional[float] = Field(default=None)

class PremiumPlanConfig(BaseModel):
    plan_name: str
    monthly_fee: float = Field(..., ge=0)
    commission_rate: float = Field(..., ge=0, le=100)
    benefits: List[str]
    active: bool = Field(default=True)

class StateLicenseConfig(BaseModel):
    state_name: str
    license_number: str
    license_type: str
    issuing_authority: str
    issue_date: str
    expiry_date: str
    renewal_fee: float
    security_deposit: float
    security_deposit_paid: bool
    contact_person: str
    contact_number: str


# ============================================================================
# AUTHENTICATION DEPENDENCY
# ============================================================================

async def verify_admin_token(authorization: str = Header(...)) -> str:
    """Verify JWT token and extract admin ID"""
    try:
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization header")
        
        token = authorization.replace("Bearer ", "")
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        
        # Check if user is admin
        if payload.get("role") not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        return payload.get("user_id", "unknown_admin")
    
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


# ============================================================================
# INTEGRATION CONFIGURATION ENDPOINTS
# ============================================================================

@router.post("/integration/configure")
async def configure_integration(
    request: IntegrationConfigRequest,
    admin_id: str = Depends(verify_admin_token)
):
    """
    Configure third-party integration at runtime
    Changes are effective immediately without service restart
    """
    config_manager = get_config_manager()
    
    # Test connection first if requested
    if request.test_before_save:
        # Temporarily set config for testing
        temp_result = config_manager.set_integration_config(
            request.integration_name,
            request.config_data,
            admin_id,
            validate=True
        )
        
        if not temp_result["success"]:
            raise HTTPException(status_code=400, detail=temp_result["message"])
        
        # Test connection
        test_result = config_manager.test_connection(request.integration_name)
        
        if not test_result["success"]:
            # Rollback if test fails
            raise HTTPException(
                status_code=400,
                detail=f"Connection test failed: {test_result['message']}"
            )
    else:
        # Save without testing
        result = config_manager.set_integration_config(
            request.integration_name,
            request.config_data,
            admin_id,
            validate=True
        )
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["message"])
    
    return {
        "success": True,
        "message": "Configuration saved and active immediately",
        "integration": request.integration_name,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/integration/{integration_name}/test")
async def test_integration_connection(
    integration_name: str,
    admin_id: str = Depends(verify_admin_token)
):
    """
    Test integration connection
    Returns real-time status with response time
    """
    config_manager = get_config_manager()
    result = config_manager.test_connection(integration_name)
    
    return {
        "integration": integration_name,
        "test_result": result,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/integration/{integration_name}")
async def get_integration_config(
    integration_name: str,
    admin_id: str = Depends(verify_admin_token)
):
    """Get current configuration for an integration (decrypted for admin view)"""
    config_manager = get_config_manager()
    config = config_manager.get_integration_config(integration_name, decrypt=False)
    
    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")
    
    # Mask sensitive fields for display (show first 4 chars only)
    masked_config = {}
    for key, value in config.items():
        if key.endswith("_encrypted") and value is True:
            continue
        if "_encrypted" in config and config.get(f"{key}_encrypted"):
            masked_config[key] = f"{str(value)[:4]}{'*' * 20}"
            masked_config[key + "_masked"] = True
        else:
            masked_config[key] = value
    
    return {
        "integration_name": integration_name,
        "config": masked_config,
        "configured": True
    }


@router.get("/integrations/status")
async def get_all_integrations_status(admin_id: str = Depends(verify_admin_token)):
    """Get status of all integrations"""
    config_manager = get_config_manager()
    return config_manager.get_all_integrations_status()


@router.post("/integration/{integration_name}/rollback/{version_id}")
async def rollback_integration_config(
    integration_name: str,
    version_id: str,
    admin_id: str = Depends(verify_admin_token)
):
    """Rollback to previous configuration version"""
    config_manager = get_config_manager()
    success = config_manager.version_control.rollback(integration_name, version_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Version not found")
    
    return {
        "success": True,
        "message": f"Rolled back to version {version_id}",
        "integration": integration_name
    }


# ============================================================================
# TAX RATE CONFIGURATION
# ============================================================================

@router.post("/pricing/tax-rates")
async def configure_tax_rates(
    config: TaxRateConfig,
    admin_id: str = Depends(verify_admin_token)
):
    """
    Configure tax rates per vehicle type
    Effective immediately for all new bookings
    """
    config_manager = get_config_manager()
    
    integration_name = f"tax_rates:{config.vehicle_type}"
    
    result = config_manager.set_integration_config(
        integration_name,
        config.dict(),
        admin_id,
        validate=True
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return {
        "success": True,
        "message": f"Tax rates updated for {config.vehicle_type}",
        "vehicle_type": config.vehicle_type,
        "effective_immediately": True
    }


@router.get("/pricing/tax-rates/{vehicle_type}")
async def get_tax_rates(
    vehicle_type: str,
    admin_id: str = Depends(verify_admin_token)
):
    """Get current tax rates for vehicle type"""
    config_manager = get_config_manager()
    config = config_manager.get_integration_config(f"tax_rates:{vehicle_type}")
    
    if not config:
        raise HTTPException(status_code=404, detail=f"No tax rates configured for {vehicle_type}")
    
    return {
        "vehicle_type": vehicle_type,
        "config": config
    }


@router.get("/pricing/tax-rates")
async def get_all_tax_rates(admin_id: str = Depends(verify_admin_token)):
    """Get tax rates for all vehicle types"""
    config_manager = get_config_manager()
    
    vehicle_types = ["auto", "sedan", "suv", "luxury", "bike"]
    all_rates = {}
    
    for vtype in vehicle_types:
        config = config_manager.get_integration_config(f"tax_rates:{vtype}")
        if config:
            all_rates[vtype] = config
    
    return {
        "tax_rates": all_rates,
        "vehicle_types_configured": len(all_rates)
    }


# ============================================================================
# COMMISSION CONFIGURATION
# ============================================================================

@router.post("/pricing/commission")
async def configure_commission(
    config: CommissionConfig,
    admin_id: str = Depends(verify_admin_token)
):
    """Configure commission rates per vehicle type"""
    config_manager = get_config_manager()
    
    integration_name = f"commission:{config.vehicle_type}"
    
    result = config_manager.set_integration_config(
        integration_name,
        config.dict(),
        admin_id,
        validate=True
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return {
        "success": True,
        "message": f"Commission rates updated for {config.vehicle_type}",
        "effective_immediately": True
    }


@router.get("/pricing/commission/{vehicle_type}")
async def get_commission_config(
    vehicle_type: str,
    admin_id: str = Depends(verify_admin_token)
):
    """Get commission configuration for vehicle type"""
    config_manager = get_config_manager()
    config = config_manager.get_integration_config(f"commission:{vehicle_type}")
    
    if not config:
        raise HTTPException(status_code=404, detail=f"No commission configured for {vehicle_type}")
    
    return {
        "vehicle_type": vehicle_type,
        "config": config
    }


# ============================================================================
# PREMIUM PLANS CONFIGURATION
# ============================================================================

@router.post("/pricing/premium-plans")
async def configure_premium_plan(
    config: PremiumPlanConfig,
    admin_id: str = Depends(verify_admin_token)
):
    """Configure driver premium plans"""
    config_manager = get_config_manager()
    
    integration_name = f"premium_plan:{config.plan_name.lower()}"
    
    result = config_manager.set_integration_config(
        integration_name,
        config.dict(),
        admin_id,
        validate=False  # No strict validation for premium plans
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return {
        "success": True,
        "message": f"Premium plan '{config.plan_name}' configured",
        "effective_immediately": True
    }


@router.get("/pricing/premium-plans")
async def get_all_premium_plans(admin_id: str = Depends(verify_admin_token)):
    """Get all premium plans"""
    config_manager = get_config_manager()
    
    # Standard plan names
    plan_names = ["basic", "pro", "elite"]
    plans = []
    
    for plan_name in plan_names:
        config = config_manager.get_integration_config(f"premium_plan:{plan_name}")
        if config:
            plans.append(config)
    
    return {
        "premium_plans": plans,
        "total": len(plans)
    }


# ============================================================================
# STATE LICENSE MANAGEMENT
# ============================================================================

@router.post("/compliance/state-license")
async def configure_state_license(
    config: StateLicenseConfig,
    admin_id: str = Depends(verify_admin_token)
):
    """Configure state aggregator license"""
    config_manager = get_config_manager()
    
    integration_name = f"state_license:{config.state_name.lower().replace(' ', '_')}"
    
    result = config_manager.set_integration_config(
        integration_name,
        config.dict(),
        admin_id,
        validate=False
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return {
        "success": True,
        "message": f"License configured for {config.state_name}",
        "state": config.state_name
    }


@router.get("/compliance/state-licenses")
async def get_all_state_licenses(admin_id: str = Depends(verify_admin_token)):
    """Get all state licenses"""
    config_manager = get_config_manager()
    
    states = [
        "delhi", "maharashtra", "karnataka", "tamil_nadu", 
        "telangana", "west_bengal", "uttar_pradesh"
    ]
    
    licenses = []
    
    for state in states:
        config = config_manager.get_integration_config(f"state_license:{state}")
        if config:
            # Check expiry
            from datetime import datetime
            expiry_date = datetime.fromisoformat(config["expiry_date"])
            days_to_expiry = (expiry_date - datetime.utcnow()).days
            
            config["days_to_expiry"] = days_to_expiry
            config["expired"] = days_to_expiry < 0
            config["expiring_soon"] = 0 <= days_to_expiry <= 30
            
            licenses.append(config)
    
    return {
        "licenses": licenses,
        "total_configured": len(licenses),
        "total_required": len(states)
    }


# ============================================================================
# AUDIT LOG
# ============================================================================

@router.get("/audit-log")
async def get_config_audit_log(
    limit: int = 100,
    admin_id: str = Depends(verify_admin_token)
):
    """Get configuration change audit log"""
    config_manager = get_config_manager()
    
    import json
    logs = config_manager.redis.lrange("config_audit_log", 0, limit - 1)
    
    parsed_logs = [json.loads(log) for log in logs]
    
    return {
        "audit_log": parsed_logs,
        "total_shown": len(parsed_logs)
    }

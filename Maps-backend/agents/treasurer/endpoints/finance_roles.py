"""
Finance Roles API Endpoints - CFO, Company Secretary, CA, Auditor
Exposes segregated financial responsibilities per Indian compliance.
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from agents.treasurer.roles import CFO, CompanySecretary, CharteredAccountant, Auditor
from agents.treasurer.ceo_briefing import CEOBriefingEngine
from shared.rbac import AdminContext, get_current_admin_or_dev, AdminRole

router = APIRouter(prefix="/finance", tags=["finance-roles"])


class MonthYearRequest(BaseModel):
    month: str
    year: int


class QuarterYearRequest(BaseModel):
    quarter: int
    year: int


def _require_admin3(admin: AdminContext):
    if admin.role not in {AdminRole.ADMIN_3, AdminRole.ADMIN_4}:
        raise HTTPException(status_code=403, detail="Admin Level 3+ required")


def _require_admin4(admin: AdminContext):
    if admin.role != AdminRole.ADMIN_4:
        raise HTTPException(status_code=403, detail="Admin Level 4 required")


@router.post("/cfo/monthly-pl")
async def get_monthly_pl(
    request: MonthYearRequest,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Generate monthly P&L report (CFO responsibility)."""
    _require_admin3(admin)
    
    cfo = CFO()
    return cfo.generate_monthly_pl_report(request.month, request.year)


@router.post("/cfo/revenue-forecast")
async def get_revenue_forecast(
    days_ahead: int = 30,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Generate revenue forecast (CFO responsibility)."""
    _require_admin3(admin)
    
    cfo = CFO()
    return cfo.get_revenue_forecast(days_ahead)


@router.post("/company-secretary/gst-return")
async def prepare_gst_return(
    request: MonthYearRequest,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Prepare GST return (Company Secretary responsibility)."""
    _require_admin3(admin)
    
    cs = CompanySecretary()
    return cs.prepare_gst_return(request.month, request.year)


@router.get("/company-secretary/compliance-status")
async def get_compliance_status(
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Get current compliance status (Company Secretary responsibility)."""
    _require_admin3(admin)
    
    cs = CompanySecretary()
    return cs.get_compliance_status()


@router.post("/chartered-accountant/tds-return")
async def prepare_tds_return(
    request: QuarterYearRequest,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Prepare TDS return (CA responsibility)."""
    _require_admin3(admin)
    
    ca = CharteredAccountant()
    return ca.prepare_tds_return(request.quarter, request.year)


@router.post("/chartered-accountant/reconcile")
async def reconcile_accounts(
    request: MonthYearRequest,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Reconcile accounts (CA responsibility)."""
    _require_admin3(admin)
    
    ca = CharteredAccountant()
    return ca.reconcile_accounts(request.month, request.year)


@router.get("/auditor/fraud-scan")
async def run_fraud_scan(
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Run fraud detection scan (Auditor responsibility)."""
    _require_admin3(admin)
    
    auditor = Auditor()
    return auditor.run_fraud_detection_scan()


@router.get("/auditor/verify-trail/{ride_uuid}")
async def verify_audit_trail(
    ride_uuid: str,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Verify audit trail for specific ride (Auditor responsibility)."""
    _require_admin3(admin)
    
    auditor = Auditor()
    return auditor.verify_audit_trail(ride_uuid)


@router.post("/auditor/monthly-report")
async def generate_audit_report(
    request: MonthYearRequest,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Generate monthly audit report (Auditor responsibility)."""
    _require_admin3(admin)
    
    auditor = Auditor()
    return auditor.generate_monthly_audit_report(request.month, request.year)


@router.post("/ceo-briefing/generate")
async def generate_ceo_briefing(
    request: MonthYearRequest,
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """
    Generate comprehensive CEO briefing (Admin Level 4 only).
    Aggregates all financial reports into a single executive briefing.
    """
    _require_admin4(admin)
    
    engine = CEOBriefingEngine()
    return engine.generate_monthly_briefing(request.month, request.year)


@router.get("/ceo-briefing/latest")
async def get_latest_briefing(
    admin: AdminContext = Depends(get_current_admin_or_dev)
) -> Dict[str, Any]:
    """Get the most recent CEO briefing (Admin Level 4 only)."""
    _require_admin4(admin)
    
    redis = get_redis()
    
    # Find latest briefing
    now = datetime.utcnow()
    month = now.strftime("%B")
    year = now.year
    
    briefing_key = f"ceo:briefing:{year}:{month}"
    
    try:
        briefing_json = redis.get(briefing_key)
        if briefing_json:
            import json
            return json.loads(briefing_json)
    except Exception as e:
        logger.error(f"Failed to retrieve CEO briefing: {e}")
    
    # If not found, generate on-demand
    engine = CEOBriefingEngine()
    return engine.generate_monthly_briefing(month, year)

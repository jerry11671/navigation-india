from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.god_mode import AdminContext, require_admin4
from app.brain.c_suite.orchestrator import CEOOrchestrator

router = APIRouter(prefix="/v1/c-suite", tags=["c_suite"])


class OpportunityRequest(BaseModel):
    type: str
    description: str
    budget_required: float = 0.0
    projected_returns: Dict[str, float] = {}
    risk_level: str = "MEDIUM"
    strategic_impact: str = "MEDIUM"
    technical_complexity: str = "LOW"
    operational_impact: str = "LOW"


@router.post("/evaluate-opportunity")
async def evaluate_opportunity(
    payload: OpportunityRequest,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Evaluate business opportunity with C-suite consultation.
    
    CEO orchestrates parallel analysis from CFO, CTO, COO.
    """
    orchestrator = CEOOrchestrator()
    
    opportunity = {
        "type": payload.type,
        "description": payload.description,
        "budget_required": payload.budget_required,
        "projected_returns": payload.projected_returns,
        "risk_level": payload.risk_level,
        "strategic_impact": payload.strategic_impact,
        "technical_complexity": payload.technical_complexity,
        "operational_impact": payload.operational_impact,
    }
    
    decision = await orchestrator.evaluate_opportunity(opportunity=opportunity)
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "decision": {
            "decision_id": decision.decision_id,
            "decision_type": decision.decision_type,
            "consulted_agents": decision.consulted_agents,
            "recommendation": decision.recommendation,
            "requires_chairman": decision.requires_chairman,
        },
    }


@router.get("/daily-meeting")
async def daily_executive_meeting(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Daily executive meeting - C-suite status reports.
    
    Each agent reports to CEO in parallel.
    """
    orchestrator = CEOOrchestrator()
    
    meeting_report = await orchestrator.daily_executive_meeting()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "meeting_report": meeting_report,
    }


@router.get("/cfo/report")
async def get_cfo_report(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CFO's daily financial report.
    """
    orchestrator = CEOOrchestrator()
    
    report = await orchestrator.cfo.generate_daily_report()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "cfo_report": {
            "revenue": str(report.revenue),
            "costs": str(report.costs),
            "profit": str(report.profit),
            "profit_margin": report.profit_margin,
            "cash_position": str(report.cash_position),
            "burn_rate": str(report.burn_rate),
            "runway_days": report.runway_days,
        },
    }


@router.get("/cto/health")
async def get_cto_health_report(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CTO's agent health report.
    """
    orchestrator = CEOOrchestrator()
    
    health_report = await orchestrator.cto.ensure_agents_healthy()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "cto_health_report": health_report,
    }


@router.get("/coo/metrics")
async def get_coo_metrics(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get COO's operational metrics.
    """
    orchestrator = CEOOrchestrator()
    
    metrics = await orchestrator.coo.monitor_operations()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "coo_metrics": {
            "rides_completed": metrics.rides_completed,
            "driver_utilization": metrics.driver_utilization,
            "rider_satisfaction": metrics.rider_satisfaction,
            "average_wait_time": metrics.average_wait_time,
            "service_uptime": metrics.service_uptime,
        },
    }


@router.get("/cfo/geographic-report")
async def get_geographic_report(
    level: str = "city",
    region: str = None,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CFO's geographic financial report.
    
    Args:
        level: "city", "district", or "state"
        region: Specific region to filter (optional)
    
    Returns:
        Financial breakdown by geographic region
    """
    orchestrator = CEOOrchestrator()
    
    report = await orchestrator.cfo.generate_geographic_report(level=level, region=region)
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "geographic_report": report,
    }


@router.get("/cfo/vehicle-report")
async def get_vehicle_type_report(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CFO's vehicle type financial report.
    
    Returns profitability analysis for each vehicle type:
    - SEDAN, SUV, HATCHBACK, AUTO, BIKE
    """
    orchestrator = CEOOrchestrator()
    
    report = await orchestrator.cfo.generate_vehicle_type_report()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "vehicle_report": report,
    }


@router.get("/cmo/competitors")
async def get_competitor_analysis(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CMO's competitor monitoring report.
    """
    orchestrator = CEOOrchestrator()
    
    report = await orchestrator.cmo.monitor_competitors()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "competitor_analysis": report,
    }


@router.get("/cmo/experiments")
async def get_growth_experiments(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CMO's growth experiments (Shadow Lab).
    """
    orchestrator = CEOOrchestrator()
    
    report = await orchestrator.cmo.run_growth_experiments()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "experiments": report,
    }


@router.get("/clo/compliance")
async def get_compliance_status(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CLO's compliance monitoring report.
    """
    orchestrator = CEOOrchestrator()
    
    report = await orchestrator.clo.monitor_compliance()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "compliance_status": report,
    }


@router.get("/cso/forecast")
async def get_strategic_forecast(
    months: int = 24,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CSO's strategic forecast.
    """
    orchestrator = CEOOrchestrator()
    
    forecast = await orchestrator.cso.generate_strategic_forecast(months=months)
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "strategic_forecast": forecast,
    }


@router.get("/chro/drivers")
async def get_driver_metrics(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CHRO's driver health metrics.
    """
    orchestrator = CEOOrchestrator()
    
    metrics = await orchestrator.chro.monitor_driver_health()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "driver_metrics": {
            "total_drivers": metrics.total_drivers,
            "active_drivers": metrics.active_drivers,
            "churn_rate": metrics.churn_rate,
            "satisfaction_score": metrics.satisfaction_score,
            "average_earnings": metrics.average_earnings,
        },
    }


@router.get("/cdo/analytics")
async def get_analytics_report(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CDO's analytics report.
    """
    orchestrator = CEOOrchestrator()
    
    report = await orchestrator.cdo.generate_analytics_report()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "analytics_report": report,
    }


@router.get("/cro/risks")
async def get_risk_assessment(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CRO's comprehensive risk assessment.
    """
    orchestrator = CEOOrchestrator()
    
    risks = await orchestrator.cro.monitor_all_risks()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "risk_assessment": risks,
    }


@router.get("/cio/integrations")
async def get_integrations_status(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get CIO's system integrations status.
    """
    orchestrator = CEOOrchestrator()
    
    status = await orchestrator.cio.monitor_integrations()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "integrations_status": status,
    }

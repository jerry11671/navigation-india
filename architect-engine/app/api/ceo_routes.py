from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.god_mode import AdminContext, require_admin4
from app.brain.strategic_ceo import StrategicCEO
from app.brain.compliance_engine import ComplianceEngine
from app.brain.incubator import Incubator

router = APIRouter(prefix="/v1/ceo", tags=["ceo_level_2100"])


class StrategicPlanRequest(BaseModel):
    title: str
    horizon_months: int = 24
    objectives: List[str]
    budget_required: float = 0.0


class ChairmanApprovalDecision(BaseModel):
    request_id: str
    approved: bool
    chairman_response: str


class MarketEventRequest(BaseModel):
    event_type: str
    severity: str
    impact_duration_months: int
    market_share_impact: float
    description: str


class RegulationRequest(BaseModel):
    name: str
    requirement: str
    deadline_timestamp: float = None
    severity: str = "MEDIUM"


@router.post("/strategic-plan")
async def create_strategic_plan(
    payload: StrategicPlanRequest,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Create a 2-year strategic plan.
    
    CEO operates on 24-month cycles, not quarterly sprints.
    """
    ceo = StrategicCEO()
    
    plan = ceo.create_strategic_plan(
        title=payload.title,
        horizon_months=payload.horizon_months,
        objectives=payload.objectives,
        budget_required=payload.budget_required,
    )
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "plan": {
            "plan_id": plan.plan_id,
            "title": plan.title,
            "horizon_months": plan.horizon_months,
            "objectives": plan.objectives,
            "milestones": plan.milestones,
            "budget_required": plan.budget_required,
            "chairman_approved": plan.chairman_approved,
            "status": plan.status,
        },
    }


@router.get("/approval-requests")
async def get_pending_approvals(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get all pending chairman approval requests.
    
    CEO never spends funds without chairman approval.
    """
    ceo = StrategicCEO()
    
    pending = ceo.get_pending_approvals()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "pending_approvals": [
            {
                "request_id": r.request_id,
                "request_type": r.request_type,
                "amount": r.amount,
                "purpose": r.purpose,
                "roi_projection": r.roi_projection,
                "risk_assessment": r.risk_assessment,
                "strategic_alignment": r.strategic_alignment,
                "requested_at": r.requested_at,
                "status": r.status,
            }
            for r in pending
        ],
        "total_pending": len(pending),
    }


@router.post("/approval-requests/{request_id}/decide")
async def chairman_decision(
    request_id: str,
    payload: ChairmanApprovalDecision,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Chairman approves or rejects a funding request.
    
    Only Admin Level 4 (Chairman) can approve fund usage.
    """
    ceo = StrategicCEO()
    
    success = ceo.approve_request(
        request_id=request_id,
        chairman_response=payload.chairman_response,
        approved=payload.approved,
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Request not found")
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "request_id": request_id,
        "decision": "APPROVED" if payload.approved else "REJECTED",
        "chairman_response": payload.chairman_response,
    }


@router.post("/market-event/evaluate")
async def evaluate_market_event(
    payload: MarketEventRequest,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Evaluate market event with strategic, non-impulsive response.
    
    CEO filters short-term noise through 2-year strategic lens.
    """
    ceo = StrategicCEO()
    
    market_event = {
        "type": payload.event_type,
        "severity": payload.severity,
        "impact_duration_months": payload.impact_duration_months,
        "market_share_impact": payload.market_share_impact,
        "description": payload.description,
    }
    
    response = ceo.evaluate_market_response(market_event=market_event)
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "market_event": market_event,
        "ceo_response": response,
    }


@router.post("/regulation/review")
async def review_regulation(
    payload: RegulationRequest,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Autonomous review of new regulation.
    
    CEO auto-reviews regulations and identifies compliance requirements.
    """
    compliance = ComplianceEngine()
    
    regulation = {
        "name": payload.name,
        "requirement": payload.requirement,
        "deadline_timestamp": payload.deadline_timestamp,
        "severity": payload.severity,
    }
    
    rule = compliance.review_regulation(regulation=regulation)
    
    if not rule:
        return {
            "ok": False,
            "admin_id": ctx.admin_id,
            "message": "Failed to review regulation",
        }
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "compliance_rule": {
            "rule_id": rule.rule_id,
            "regulation_name": rule.regulation_name,
            "requirement": rule.requirement,
            "affected_services": rule.affected_services,
            "deadline": rule.deadline,
            "severity": rule.severity,
            "auto_fixable": rule.auto_fixable,
        },
    }


@router.post("/compliance/{rule_id}/auto-fix")
async def auto_fix_compliance(
    rule_id: str,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Automatically fix compliance issue.
    
    Level 6 Autonomy: CEO auto-deploys compliance fixes for known patterns.
    """
    compliance = ComplianceEngine()
    
    fix = compliance.auto_fix_compliance(rule_id=rule_id)
    
    if not fix:
        return {
            "ok": False,
            "admin_id": ctx.admin_id,
            "message": "Rule not auto-fixable or not found. Manual review required.",
        }
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "compliance_fix": {
            "fix_id": fix.fix_id,
            "rule_id": fix.rule_id,
            "file_path": fix.file_path,
            "fix_description": fix.fix_description,
            "deployed": fix.deployed,
            "deployed_at": fix.deployed_at,
        },
        "message": "Compliance fix auto-deployed successfully",
    }


@router.get("/compliance/pending")
async def get_pending_compliance(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get pending compliance issues.
    """
    compliance = ComplianceEngine()
    
    pending = compliance.get_pending_compliance()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "pending_compliance": [
            {
                "rule_id": r.rule_id,
                "regulation_name": r.regulation_name,
                "requirement": r.requirement,
                "affected_services": r.affected_services,
                "deadline": r.deadline,
                "severity": r.severity,
                "auto_fixable": r.auto_fixable,
            }
            for r in pending
        ],
        "total_pending": len(pending),
    }


@router.get("/agents/health")
async def check_agent_health(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Check health of all agents (Netra, Dharma, Chanakya, etc.).
    
    CEO ensures agents are up-to-date with technology and security.
    """
    incubator = Incubator()
    
    health_report = await incubator.ensure_agents_healthy()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "health_report": health_report,
    }

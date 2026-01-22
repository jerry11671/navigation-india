from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.god_mode import AdminContext, require_admin4
from app.brain.c_suite.cms import ChiefMarketingStrategist, Quarter

router = APIRouter(prefix="/v1/marketing", tags=["marketing_strategy"])


class ApprovalDecision(BaseModel):
    plan_id: str
    approved: bool
    chairman_notes: str = ""


@router.post("/generate-year-1-plan")
async def generate_year_1_plan(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Generate comprehensive 1-year marketing plan.
    
    CMS develops strategy focused on:
    - Fare pricing advantage (8-12% cheaper than Uber/Ola)
    - Superior user experience
    - Quarterly execution targets
    - Budget allocation
    """
    cms = ChiefMarketingStrategist()
    
    plan = cms.generate_year_1_plan()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "plan": {
            "plan_id": plan.plan_id,
            "year": plan.year,
            "theme": plan.theme,
            "positioning": plan.positioning,
            "competitive_advantages": plan.competitive_advantages,
            "quarterly_targets": [
                {
                    "quarter": qt.quarter.value,
                    "target_rides": qt.target_rides,
                    "target_revenue": qt.target_revenue,
                    "marketing_budget": qt.marketing_budget,
                    "key_initiatives": qt.key_initiatives,
                }
                for qt in plan.quarterly_targets
            ],
            "total_budget": plan.total_budget,
            "chairman_approved": plan.chairman_approved,
        },
        "message": f"Year 1 marketing plan generated. Total budget: ₹{plan.total_budget:,.0f}. Awaiting chairman approval.",
    }


@router.get("/quarterly-plan/{year}/{quarter}")
async def get_quarterly_execution_plan(
    year: int,
    quarter: str,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get detailed quarterly execution plan.
    
    Returns:
    - Monthly breakdown
    - Weekly tasks
    - Success metrics
    - Budget allocation
    """
    cms = ChiefMarketingStrategist()
    
    execution_plan = cms.generate_quarterly_execution_plan(
        year=year,
        quarter=Quarter(quarter),
    )
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "execution_plan": execution_plan,
    }


@router.get("/progress/{year}/{quarter}")
async def track_quarterly_progress(
    year: int,
    quarter: str,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Track progress against quarterly targets.
    
    Shows:
    - Target vs actual rides
    - Target vs actual revenue
    - Progress percentage
    - Status (ON_TRACK, BEHIND, EXCEEDING)
    - Recommendations
    """
    cms = ChiefMarketingStrategist()
    
    progress = cms.track_progress(year=year, quarter=Quarter(quarter))
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "progress_report": progress,
    }


@router.post("/approve-plan")
async def approve_marketing_plan(
    payload: ApprovalDecision,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Chairman approves marketing plan and budget.
    """
    # Update plan approval status
    # Placeholder: In production, update plan in database
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "plan_id": payload.plan_id,
        "decision": "APPROVED" if payload.approved else "REJECTED",
        "chairman_notes": payload.chairman_notes,
        "message": f"Marketing plan {'approved' if payload.approved else 'rejected'}. Budget {'allocated' if payload.approved else 'not allocated'}.",
    }


@router.post("/generate-autonomous-campaigns")
async def generate_autonomous_campaigns(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Autonomously generate marketing campaigns based on:
    - Festivals (Diwali, Eid, Holi)
    - Cricket matches (IPL, World Cup)
    - Weather (Monsoon, Heatwave)
    - Political events (Elections)
    
    CMS generates campaigns automatically without human input.
    """
    cms = ChiefMarketingStrategist()
    
    campaigns = await cms.generate_autonomous_campaigns()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "campaigns_generated": len(campaigns),
        "campaigns": campaigns,
        "total_budget_required": sum(c.get("budget", 0) for c in campaigns),
        "campaigns_requiring_approval": len([c for c in campaigns if c.get("chairman_approval_required")]),
        "message": f"Generated {len(campaigns)} autonomous campaigns based on upcoming events.",
    }


@router.post("/optimize-budget")
async def optimize_budget_allocation(
    current_spend: Dict[str, float],
    current_roi: Dict[str, float],
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Dynamically optimize budget allocation.
    
    CMS analyzes ROI and:
    - Cuts low-ROI channels (< 2x)
    - Increases high-ROI channels (> 5x)
    - Reallocates budget for maximum efficiency
    """
    cms = ChiefMarketingStrategist()
    
    optimization = await cms.optimize_budget_allocation(
        current_spend=current_spend,
        current_roi=current_roi,
    )
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "optimization": optimization,
    }

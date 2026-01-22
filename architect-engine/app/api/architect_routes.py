from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.god_mode import AdminContext, require_admin4
from app.brain.resonance import ResonanceMetric
from app.brain.nudge_director import NudgeDirector
from app.brain.shadow_lab import ShadowLab
from app.services.log_intelligence import LogIntelligence

router = APIRouter(prefix="/v1/architect", tags=["architect"])


class FindingsRequest(BaseModel):
    hours: int = 1
    severity_filter: str = "ALL"


class ConversationPrompt(BaseModel):
    prompt_id: str
    message: str
    context: Dict[str, Any]
    requires_response: bool


@router.get("/findings")
async def get_findings(
    hours: int = 1,
    severity: str = "ALL",
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get Architect findings and gaps from logs.
    
    Admin4 protected endpoint for polling/streaming findings.
    """
    log_intel = LogIntelligence()
    
    if not log_intel.is_enabled():
        return {
            "ok": True,
            "admin_id": ctx.admin_id,
            "enabled": False,
            "message": "Log Intelligence is disabled. Configure LOG_INTELLIGENCE_URL to enable.",
            "findings": [],
        }
    
    # Scan logs for gaps
    gaps = await log_intel.scan_logs(hours=hours)
    
    # Filter by severity if specified
    if severity != "ALL":
        gaps = [g for g in gaps if g.severity == severity]
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "enabled": True,
        "hours_scanned": hours,
        "findings": [
            {
                "gap_type": g.gap_type,
                "severity": g.severity,
                "description": g.description,
                "detected_at": g.detected_at,
                "log_sample": g.log_sample,
                "recommended_fix": g.recommended_fix,
            }
            for g in gaps
        ],
        "total_findings": len(gaps),
    }


@router.get("/prompts")
async def get_conversation_prompts(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get conversation prompts from the Architect.
    
    These are questions/requests the Architect has for the admin.
    """
    # Placeholder: In production, this would fetch from a queue
    prompts: List[ConversationPrompt] = []
    
    # Example: Shadow Lab experiment approval
    shadow_lab = ShadowLab()
    active_experiments = shadow_lab.get_active_experiments()
    
    for exp in active_experiments:
        summary = shadow_lab.get_experiment_summary(exp.experiment_id)
        if summary and summary.get("auto_scaled"):
            prompts.append(
                ConversationPrompt(
                    prompt_id=f"exp_{exp.experiment_id}",
                    message=summary["friendly_message"],
                    context={"experiment": summary},
                    requires_response=False,
                )
            )
    
    # Example: Resonance state change
    resonance = ResonanceMetric()
    trend = resonance.get_resonance_trend(days=1)
    
    if trend["trend"] == "DECLINING":
        prompts.append(
            ConversationPrompt(
                prompt_id="resonance_declining",
                message=f"Trust is declining (resonance {trend['current']:.1f}). I've switched to HEAL mode. Want me to explain what triggered this?",
                context={"resonance": trend},
                requires_response=True,
            )
        )
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "prompts": [
            {
                "prompt_id": p.prompt_id,
                "message": p.message,
                "context": p.context,
                "requires_response": p.requires_response,
            }
            for p in prompts
        ],
        "total_prompts": len(prompts),
    }


@router.post("/prompts/{prompt_id}/respond")
async def respond_to_prompt(
    prompt_id: str,
    response: str,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Respond to an Architect conversation prompt.
    """
    # Placeholder: In production, this would process the response
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "prompt_id": prompt_id,
        "response_received": response,
        "message": "Response recorded. Thanks for the feedback!",
    }


@router.get("/resonance")
async def get_resonance(
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get current resonance score and strategic state.
    """
    resonance = ResonanceMetric()
    
    # Calculate current resonance
    score = resonance.calculate_resonance(
        cultural_decisions=[],
        user_feedback=[],
        operational_metrics={"demand_level": "MEDIUM"},
    )
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "resonance": {
            "overall_score": score.overall_score,
            "cultural_alignment": score.cultural_alignment,
            "user_trust": score.user_trust,
            "operational_efficiency": score.operational_efficiency,
            "strategic_state": score.strategic_state,
            "margin_adjustment": score.margin_adjustment,
            "reasoning": score.reasoning,
            "components": score.components,
        },
    }


@router.get("/nudges")
async def get_nudge_recommendations(
    surge: float = 1.0,
    context: str = "NORMAL",
    wait_time: int = 0,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get behavioral nudge recommendations for pricing.
    """
    nudge_director = NudgeDirector()
    
    frame = nudge_director.get_pricing_frame(
        surge_multiplier=surge,
        context=context,
        wait_time_minutes=wait_time,
    )
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "nudge": frame,
    }


@router.get("/experiments")
async def get_experiments(
    status: str = "ALL",
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Get Shadow Lab experiments.
    """
    shadow_lab = ShadowLab()
    
    if status == "ACTIVE":
        experiments = shadow_lab.get_active_experiments()
    elif status == "SCALED":
        experiments = shadow_lab.get_scaled_experiments()
    else:
        experiments = shadow_lab._experiments
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "experiments": [
            {
                "experiment_id": exp.experiment_id,
                "name": exp.name,
                "description": exp.description,
                "status": exp.status,
                "test_group_size": f"{exp.test_group_size*100:.1f}%",
                "control_metric": exp.control_metric,
                "test_metric": exp.test_metric,
                "auto_scaled": exp.auto_scaled,
            }
            for exp in experiments
        ],
        "total_experiments": len(experiments),
    }

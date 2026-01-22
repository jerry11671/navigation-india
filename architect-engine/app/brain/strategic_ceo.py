from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig


@dataclass
class StrategicPlan:
    plan_id: str
    title: str
    horizon_months: int
    objectives: List[str]
    milestones: List[Dict[str, Any]]
    budget_required: float
    chairman_approved: bool
    created_at: float
    status: str


@dataclass
class ChairmanApprovalRequest:
    request_id: str
    request_type: str
    amount: float
    purpose: str
    roi_projection: Dict[str, float]
    risk_assessment: str
    strategic_alignment: str
    requested_at: float
    status: str
    chairman_response: Optional[str] = None


class StrategicCEO:
    """
    Level 2100 Agentic CEO System
    
    Characteristics:
    - 2-year strategic planning horizon
    - Non-impulsive market responses
    - Chairman approval required for fund usage
    - Political neutrality (unless regulatory compliance required)
    - Measured advertising strategy
    - Level 6 autonomy within boundaries
    
    Philosophy: Think long-term, act deliberately, respect authority.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._strategic_plans_path = base_dir / "strategic_plans.json"
        self._approval_requests_path = base_dir / "chairman_approvals.json"
        self._strategic_plans: List[StrategicPlan] = []
        self._approval_requests: List[ChairmanApprovalRequest] = []
        self._load_data()

    def create_strategic_plan(
        self,
        *,
        title: str,
        horizon_months: int = 24,
        objectives: List[str],
        budget_required: float = 0.0,
    ) -> StrategicPlan:
        """
        Create a 2-year strategic plan.
        
        CEO thinks in 24-month cycles, not quarterly sprints.
        """
        plan = StrategicPlan(
            plan_id=f"plan_{int(time.time())}",
            title=title,
            horizon_months=horizon_months,
            objectives=objectives,
            milestones=self._generate_milestones(horizon_months, objectives),
            budget_required=budget_required,
            chairman_approved=False,
            created_at=time.time(),
            status="DRAFT",
        )

        self._strategic_plans.append(plan)
        self._save_strategic_plans()

        print(f"📋 Strategic CEO: Created {horizon_months}-month plan '{title}'")
        print(f"   Budget required: ₹{budget_required:,.0f}")
        print(f"   Objectives: {len(objectives)}")

        return plan

    def request_chairman_approval(
        self,
        *,
        request_type: str,
        amount: float,
        purpose: str,
        roi_projection: Dict[str, float],
        risk_assessment: str,
    ) -> ChairmanApprovalRequest:
        """
        Request chairman approval for fund usage.
        
        CEO NEVER spends money autonomously. Always asks permission.
        """
        # Calculate strategic alignment score
        strategic_alignment = self._assess_strategic_alignment(purpose)

        request = ChairmanApprovalRequest(
            request_id=f"approval_{int(time.time())}",
            request_type=request_type,
            amount=amount,
            purpose=purpose,
            roi_projection=roi_projection,
            risk_assessment=risk_assessment,
            strategic_alignment=strategic_alignment,
            requested_at=time.time(),
            status="PENDING",
        )

        self._approval_requests.append(request)
        self._save_approval_requests()

        print(f"🔔 Chairman Approval Request: {request_type}")
        print(f"   Amount: ₹{amount:,.0f}")
        print(f"   Purpose: {purpose}")
        print(f"   ROI Projection: {roi_projection}")
        print(f"   Risk: {risk_assessment}")
        print(f"   Awaiting chairman decision...")

        return request

    def evaluate_market_response(
        self, *, market_event: Dict[str, Any], urgency: str = "LOW"
    ) -> Dict[str, Any]:
        """
        Evaluate market events with strategic, non-impulsive response.
        
        CEO does NOT react impulsively to market fluctuations.
        Considers 2-year impact before acting.
        """
        event_type = market_event.get("type", "unknown")
        severity = market_event.get("severity", "LOW")

        # Strategic filter: Is this event significant for 2-year horizon?
        if not self._is_strategically_significant(market_event):
            return {
                "response": "MONITOR",
                "reasoning": "Event not significant for 2-year strategic horizon. Monitoring only.",
                "action": None,
                "timeline": "No immediate action required",
            }

        # Non-impulsive advertising response
        if event_type == "competitor_surge" and urgency == "HIGH":
            return {
                "response": "MEASURED",
                "reasoning": "Competitor surge detected. Responding with measured brand positioning, not panic advertising.",
                "action": "organic_content_strategy",
                "timeline": "3-month brand campaign (not impulsive ads)",
                "budget_required": 0.0,  # Organic strategy, no spend
            }

        # Strategic response framework
        return {
            "response": "STRATEGIC",
            "reasoning": f"Event '{event_type}' analyzed. Recommending strategic response aligned with 2-year plan.",
            "action": "strategic_positioning",
            "timeline": "6-12 months",
            "requires_chairman_approval": True,
        }

    def filter_political_noise(
        self, *, political_event: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Filter political events - CEO ignores politics unless regulatory compliance required.
        
        Political neutrality: CEO focuses on business, not politics.
        Exception: Strict regulatory guidelines that require compliance.
        """
        event_type = political_event.get("type", "")
        has_regulatory_impact = political_event.get("regulatory_impact", False)
        compliance_required = political_event.get("compliance_required", False)

        # Ignore political noise
        if not has_regulatory_impact and not compliance_required:
            print(f"🔇 Political Filter: Ignoring '{event_type}' (no regulatory impact)")
            return None

        # Regulatory compliance required
        if compliance_required:
            return {
                "action": "COMPLIANCE_REVIEW",
                "event": event_type,
                "reasoning": "Strict regulatory guidelines detected. Initiating autonomous compliance review.",
                "next_step": "auto_compliance_engine",
            }

        return None

    def _is_strategically_significant(self, event: Dict[str, Any]) -> bool:
        """
        Determine if market event is significant for 2-year strategic horizon.
        
        Filters out noise and short-term fluctuations.
        """
        severity = event.get("severity", "LOW")
        impact_duration = event.get("impact_duration_months", 0)
        market_share_impact = event.get("market_share_impact", 0.0)

        # Significant if:
        # 1. High severity + long-term impact (> 6 months)
        # 2. Market share impact > 5%
        # 3. Regulatory/compliance event

        if severity == "CRITICAL" and impact_duration >= 6:
            return True

        if abs(market_share_impact) > 0.05:  # 5% market share impact
            return True

        if event.get("type") in ["regulatory_change", "compliance_requirement"]:
            return True

        return False

    def _assess_strategic_alignment(self, purpose: str) -> str:
        """
        Assess how well a spending request aligns with strategic plans.
        """
        # Check against active strategic plans
        active_plans = [p for p in self._strategic_plans if p.status == "ACTIVE"]

        for plan in active_plans:
            for objective in plan.objectives:
                if objective.lower() in purpose.lower():
                    return f"HIGH - Aligns with strategic objective: {objective}"

        return "MEDIUM - General business investment"

    def _generate_milestones(
        self, horizon_months: int, objectives: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Generate strategic milestones for the planning horizon.
        """
        milestones = []
        intervals = [3, 6, 12, 18, 24]  # Quarterly + annual milestones

        for month in intervals:
            if month <= horizon_months:
                milestone = {
                    "month": month,
                    "title": f"Month {month} Checkpoint",
                    "objectives_review": objectives[:2] if objectives else [],
                    "status": "PENDING",
                }
                milestones.append(milestone)

        return milestones

    def approve_request(
        self, *, request_id: str, chairman_response: str, approved: bool
    ) -> bool:
        """
        Chairman approves or rejects a funding request.
        """
        for i, request in enumerate(self._approval_requests):
            if request.request_id == request_id:
                self._approval_requests[i] = ChairmanApprovalRequest(
                    request_id=request.request_id,
                    request_type=request.request_type,
                    amount=request.amount,
                    purpose=request.purpose,
                    roi_projection=request.roi_projection,
                    risk_assessment=request.risk_assessment,
                    strategic_alignment=request.strategic_alignment,
                    requested_at=request.requested_at,
                    status="APPROVED" if approved else "REJECTED",
                    chairman_response=chairman_response,
                )
                self._save_approval_requests()

                print(f"✅ Chairman Decision: {'APPROVED' if approved else 'REJECTED'}")
                print(f"   Request: {request.request_type}")
                print(f"   Response: {chairman_response}")

                return True

        return False

    def get_pending_approvals(self) -> List[ChairmanApprovalRequest]:
        """
        Get all pending chairman approval requests.
        """
        return [r for r in self._approval_requests if r.status == "PENDING"]

    def _load_data(self) -> None:
        """
        Load strategic plans and approval requests.
        """
        # Load strategic plans
        if self._strategic_plans_path.exists():
            try:
                data = json.loads(self._strategic_plans_path.read_text(encoding="utf-8"))
                self._strategic_plans = [
                    StrategicPlan(
                        plan_id=p["plan_id"],
                        title=p["title"],
                        horizon_months=p["horizon_months"],
                        objectives=p["objectives"],
                        milestones=p["milestones"],
                        budget_required=p["budget_required"],
                        chairman_approved=p["chairman_approved"],
                        created_at=p["created_at"],
                        status=p["status"],
                    )
                    for p in data
                ]
            except Exception:
                self._strategic_plans = []

        # Load approval requests
        if self._approval_requests_path.exists():
            try:
                data = json.loads(self._approval_requests_path.read_text(encoding="utf-8"))
                self._approval_requests = [
                    ChairmanApprovalRequest(
                        request_id=r["request_id"],
                        request_type=r["request_type"],
                        amount=r["amount"],
                        purpose=r["purpose"],
                        roi_projection=r["roi_projection"],
                        risk_assessment=r["risk_assessment"],
                        strategic_alignment=r["strategic_alignment"],
                        requested_at=r["requested_at"],
                        status=r["status"],
                        chairman_response=r.get("chairman_response"),
                    )
                    for r in data
                ]
            except Exception:
                self._approval_requests = []

    def _save_strategic_plans(self) -> None:
        """
        Save strategic plans to disk.
        """
        data = [
            {
                "plan_id": p.plan_id,
                "title": p.title,
                "horizon_months": p.horizon_months,
                "objectives": p.objectives,
                "milestones": p.milestones,
                "budget_required": p.budget_required,
                "chairman_approved": p.chairman_approved,
                "created_at": p.created_at,
                "status": p.status,
            }
            for p in self._strategic_plans
        ]

        self._strategic_plans_path.parent.mkdir(parents=True, exist_ok=True)
        self._strategic_plans_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _save_approval_requests(self) -> None:
        """
        Save approval requests to disk.
        """
        data = [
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
                "chairman_response": r.chairman_response,
            }
            for r in self._approval_requests
        ]

        self._approval_requests_path.parent.mkdir(parents=True, exist_ok=True)
        self._approval_requests_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig
from app.core.structured_logger import create_logger, LogCategory, set_correlation_id
from app.brain.c_suite.cfo import CFO
from app.brain.c_suite.cto import CTO
from app.brain.c_suite.coo import COO
from app.brain.c_suite.cmo import CMO
from app.brain.c_suite.clo import CLO
from app.brain.c_suite.cso import CSO
from app.brain.c_suite.chro import CHRO
from app.brain.c_suite.cdo import CDO
from app.brain.c_suite.cro import CRO
from app.brain.c_suite.cio import CIO


@dataclass
class ExecutiveDecision:
    decision_id: str
    decision_type: str
    initiated_by: str
    consulted_agents: List[str]
    recommendation: str
    requires_chairman: bool
    created_at: float


class CEOOrchestrator:
    """
    CEO Orchestration Layer - Coordinates C-Suite Agents
    
    The CEO doesn't do everything - it delegates to specialists:
    - CFO: Financial decisions
    - CTO: Technical decisions
    - COO: Operational decisions
    - CMO: Marketing decisions
    - CLO: Legal/compliance decisions
    - CSO: Strategic planning
    
    CEO's role: Coordinate, synthesize, decide, escalate to chairman when needed.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[3]
        self._decisions_path = base_dir / "executive_decisions.json"
        self._decisions: List[Dict[str, Any]] = []
        self.logger = create_logger("CEO", LogCategory.AGENT)
        
        # Initialize C-suite agents (complete with CRO & CIO)
        self.cfo = CFO(config=config)
        self.cto = CTO(config=config)
        self.coo = COO(config=config)
        self.cmo = CMO(config=config)
        self.clo = CLO(config=config)
        self.cso = CSO(config=config)
        self.chro = CHRO(config=config)
        self.cdo = CDO(config=config)
        self.cro = CRO(config=config)
        self.cio = CIO(config=config)
        
        self._load_decisions()

    async def evaluate_opportunity(
        self, *, opportunity: Dict[str, Any]
    ) -> ExecutiveDecision:
        """
        Evaluate business opportunity by consulting C-suite.
        
        CEO orchestrates multi-agent analysis in parallel.
        """
        opportunity_type = opportunity.get("type", "")
        correlation_id = f"opp_{int(time.time())}"
        set_correlation_id(correlation_id)
        
        self.logger.operation_started(
            "evaluate_opportunity",
            opportunity_type=opportunity_type,
            budget_required=opportunity.get("budget_required", 0)
        )
        
        print(f"🎯 CEO: Evaluating opportunity - {opportunity_type}")
        print(f"   Consulting C-suite agents in parallel...")
        
        # Parallel consultation (all C-suite)
        tasks = [
            self._consult_cfo(opportunity),
            self._consult_cto(opportunity),
            self._consult_coo(opportunity),
            self._consult_cmo(opportunity),
            self._consult_clo(opportunity),
            self._consult_cso(opportunity),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Log any agent failures
        for i, (agent_name, result) in enumerate(zip(["CFO", "CTO", "COO", "CMO", "CLO", "CSO"], results)):
            if isinstance(result, Exception):
                self.logger.error(f"{agent_name} consultation failed", error=result, opportunity_type=opportunity_type)
        
        cfo_analysis = results[0] if not isinstance(results[0], Exception) else {}
        cto_analysis = results[1] if not isinstance(results[1], Exception) else {}
        coo_analysis = results[2] if not isinstance(results[2], Exception) else {}
        cmo_analysis = results[3] if not isinstance(results[3], Exception) else {}
        clo_analysis = results[4] if not isinstance(results[4], Exception) else {}
        cso_analysis = results[5] if not isinstance(results[5], Exception) else {}
        
        # Synthesize recommendations
        recommendation = self._synthesize_recommendations(
            opportunity=opportunity,
            cfo_analysis=cfo_analysis,
            cto_analysis=cto_analysis,
            coo_analysis=coo_analysis,
            cmo_analysis=cmo_analysis,
            clo_analysis=clo_analysis,
            cso_analysis=cso_analysis,
        )
        
        # Determine if chairman approval needed
        requires_chairman = (
            opportunity.get("budget_required", 0) > 0 or
            opportunity.get("strategic_impact", "LOW") == "HIGH"
        )
        
        decision = ExecutiveDecision(
            decision_id=f"decision_{int(time.time())}",
            decision_type=opportunity_type,
            initiated_by="CEO",
            consulted_agents=["CFO", "CTO", "COO", "CMO", "CLO", "CSO", "CRO", "CIO"],
            recommendation=recommendation,
            requires_chairman=requires_chairman,
            created_at=time.time(),
        )
        
        self._save_decision(decision)
        
        # Log final decision
        self.logger.info(
            f"Decision: {recommendation}",
            decision_id=decision.decision_id,
            recommendation=recommendation,
            requires_chairman=requires_chairman,
            consulted_agents=decision.consulted_agents
        )
        
        if requires_chairman:
            self.logger.warning(
                "Chairman approval required",
                decision_id=decision.decision_id,
                budget_required=opportunity.get("budget_required", 0)
            )
        
        return decision

    async def _consult_cfo(self, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get CFO's financial analysis.
        """
        budget_required = opportunity.get("budget_required", 0)
        projected_returns = opportunity.get("projected_returns", {})
        risk_level = opportunity.get("risk_level", "MEDIUM")
        
        if budget_required > 0:
            roi_analysis = self.cfo.calculate_roi(
                investment=budget_required,
                projected_returns=projected_returns,
                risk_level=risk_level,
            )
            return {
                "agent": "CFO",
                "analysis": roi_analysis,
                "recommendation": roi_analysis["recommendation"],
            }
        
        return {
            "agent": "CFO",
            "analysis": {"no_budget_required": True},
            "recommendation": "NEUTRAL",
        }

    async def _consult_cto(self, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get CTO's technical feasibility analysis.
        """
        technical_complexity = opportunity.get("technical_complexity", "LOW")
        
        if technical_complexity in ["HIGH", "CRITICAL"]:
            return {
                "agent": "CTO",
                "analysis": {"complexity": technical_complexity},
                "recommendation": "REQUIRES_ARCHITECTURE_REVIEW",
            }
        
        return {
            "agent": "CTO",
            "analysis": {"complexity": technical_complexity},
            "recommendation": "FEASIBLE",
        }

    async def _consult_coo(self, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get COO's operational impact analysis.
        """
        operational_impact = opportunity.get("operational_impact", "LOW")
        
        return {
            "agent": "COO",
            "analysis": {"impact": operational_impact},
            "recommendation": "MANAGEABLE" if operational_impact != "HIGH" else "REQUIRES_PLANNING",
        }

    async def _consult_cmo(self, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get CMO's marketing analysis.
        """
        market_impact = opportunity.get("market_impact", "LOW")
        
        return {
            "agent": "CMO",
            "analysis": {"market_impact": market_impact},
            "recommendation": "APPROVE" if market_impact != "NEGATIVE" else "REJECT",
        }

    async def _consult_clo(self, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get CLO's legal risk analysis.
        """
        legal_risk = self.clo.assess_legal_risk(action=opportunity)
        
        return {
            "agent": "CLO",
            "analysis": {"risk": legal_risk.severity},
            "recommendation": "APPROVE" if legal_risk.severity != "CRITICAL" else "REJECT",
        }

    async def _consult_cso(self, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get CSO's strategic alignment analysis.
        """
        strategic_impact = opportunity.get("strategic_impact", "MEDIUM")
        
        return {
            "agent": "CSO",
            "analysis": {"strategic_impact": strategic_impact},
            "recommendation": "APPROVE" if strategic_impact in ["HIGH", "MEDIUM"] else "NEUTRAL",
        }

    def _synthesize_recommendations(
        self,
        *,
        opportunity: Dict[str, Any],
        cfo_analysis: Dict[str, Any],
        cto_analysis: Dict[str, Any],
        coo_analysis: Dict[str, Any],
        cmo_analysis: Dict[str, Any],
        clo_analysis: Dict[str, Any],
        cso_analysis: Dict[str, Any],
    ) -> str:
        """
        Synthesize C-suite recommendations into CEO decision.
        
        WEIGHTED VOTING SYSTEM:
        - CFO gets 2x weight for financial decisions
        - CTO gets 2x weight for technical decisions
        - CLO gets 2x weight for legal/compliance decisions
        - All others get 1x weight
        
        Any REJECT = CEO rejects (veto power).
        """
        opportunity_type = opportunity.get("type", "")
        
        # Determine decision domain
        is_financial = any(word in opportunity_type.lower() for word in ["investment", "budget", "financial", "funding"])
        is_technical = any(word in opportunity_type.lower() for word in ["technical", "infrastructure", "deployment", "architecture"])
        is_legal = any(word in opportunity_type.lower() for word in ["legal", "compliance", "regulatory", "contract"])
        
        # Extract recommendations
        cfo_rec = cfo_analysis.get("recommendation", "NEUTRAL")
        cto_rec = cto_analysis.get("recommendation", "NEUTRAL")
        coo_rec = coo_analysis.get("recommendation", "NEUTRAL")
        cmo_rec = cmo_analysis.get("recommendation", "NEUTRAL")
        clo_rec = clo_analysis.get("recommendation", "NEUTRAL")
        cso_rec = cso_analysis.get("recommendation", "NEUTRAL")
        
        # Veto power: Any REJECT = CEO rejects
        if "REJECT" in [cfo_rec, cto_rec, coo_rec, cmo_rec, clo_rec, cso_rec]:
            return "REJECT"
        
        # Weighted voting
        approval_score = 0
        total_weight = 0
        
        # CFO vote (2x weight for financial, 1x otherwise)
        cfo_weight = 2.0 if is_financial else 1.0
        if cfo_rec in ["APPROVE", "FEASIBLE", "MANAGEABLE"]:
            approval_score += cfo_weight
        total_weight += cfo_weight
        
        # CTO vote (2x weight for technical, 1x otherwise)
        cto_weight = 2.0 if is_technical else 1.0
        if cto_rec in ["APPROVE", "FEASIBLE", "MANAGEABLE"]:
            approval_score += cto_weight
        total_weight += cto_weight
        
        # CLO vote (2x weight for legal, 1x otherwise)
        clo_weight = 2.0 if is_legal else 1.0
        if clo_rec in ["APPROVE", "FEASIBLE", "MANAGEABLE"]:
            approval_score += clo_weight
        total_weight += clo_weight
        
        # Other agents (1x weight)
        for rec in [coo_rec, cmo_rec, cso_rec]:
            if rec in ["APPROVE", "FEASIBLE", "MANAGEABLE"]:
                approval_score += 1.0
            total_weight += 1.0
        
        # Calculate approval percentage
        approval_percent = (approval_score / total_weight) * 100 if total_weight > 0 else 0
        
        # If > 60% weighted approval, CEO approves
        if approval_percent >= 60:
            return "APPROVE"
        
        # Mixed signals - CEO requests more analysis
        return "REQUIRES_FURTHER_ANALYSIS"

    async def daily_executive_meeting(self) -> Dict[str, Any]:
        """
        Daily executive meeting - each C-suite agent reports status.
        
        CEO coordinates and identifies cross-functional issues.
        """
        print("🏢 CEO: Daily Executive Meeting")
        
        # Parallel status reports (all C-suite including CRO & CIO)
        tasks = [
            self.cfo.generate_daily_report(),
            self.cto.ensure_agents_healthy(),
            self.coo.monitor_operations(),
            self.cmo.monitor_competitors(),
            self.clo.monitor_compliance(),
            self.cso.generate_strategic_forecast(months=3),
            self.chro.monitor_driver_health(),
            self.cdo.monitor_data_quality(),
            self.cro.monitor_all_risks(),
            self.cio.monitor_integrations(),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        cfo_report = results[0] if not isinstance(results[0], Exception) else None
        cto_health = results[1] if not isinstance(results[1], Exception) else None
        coo_metrics = results[2] if not isinstance(results[2], Exception) else None
        cmo_report = results[3] if not isinstance(results[3], Exception) else None
        clo_compliance = results[4] if not isinstance(results[4], Exception) else None
        cso_forecast = results[5] if not isinstance(results[5], Exception) else None
        chro_drivers = results[6] if not isinstance(results[6], Exception) else None
        cdo_data = results[7] if not isinstance(results[7], Exception) else None
        cro_risks = results[8] if not isinstance(results[8], Exception) else None
        cio_integrations = results[9] if not isinstance(results[9], Exception) else None
        
        # Identify issues
        issues = []
        
        if cfo_report and cfo_report.runway_days < 30:
            issues.append({
                "severity": "CRITICAL",
                "agent": "CFO",
                "issue": f"Cash runway only {cfo_report.runway_days} days",
                "action": "Request chairman approval for funding",
            })
        
        if cto_health and cto_health.get("unhealthy", 0) > 0:
            issues.append({
                "severity": "MEDIUM",
                "agent": "CTO",
                "issue": f"{cto_health['unhealthy']} agents need updates",
                "action": "CTO auto-updating agents",
            })
        
        if coo_metrics and coo_metrics.rider_satisfaction < 4.0:
            issues.append({
                "severity": "MEDIUM",
                "agent": "COO",
                "issue": f"Rider satisfaction low: {coo_metrics.rider_satisfaction}/5",
                "action": "COO investigating service quality",
            })
        
        if cmo_report and cmo_report.get("new_competitors", 0) > 2:
            issues.append({
                "severity": "MEDIUM",
                "agent": "CMO",
                "issue": f"{cmo_report['new_competitors']} new competitors detected",
                "action": "CMO analyzing competitive response",
            })
        
        if clo_compliance and clo_compliance.get("critical", 0) > 0:
            issues.append({
                "severity": "HIGH",
                "agent": "CLO",
                "issue": f"{clo_compliance['critical']} critical compliance issues",
                "action": "CLO auto-deploying fixes",
            })
        
        if chro_drivers and chro_drivers.churn_rate > 0.15:
            issues.append({
                "severity": "HIGH",
                "agent": "CHRO",
                "issue": f"Driver churn rate high: {chro_drivers.churn_rate*100:.1f}%",
                "action": "CHRO launching retention program",
            })
        
        if cro_risks and cro_risks.get("critical_risks", 0) > 0:
            issues.append({
                "severity": "CRITICAL",
                "agent": "CRO",
                "issue": f"{cro_risks['critical_risks']} critical risks identified",
                "action": "CRO coordinating mitigation with C-suite",
            })
        
        if cio_integrations and cio_integrations.get("unhealthy", 0) > 0:
            issues.append({
                "severity": "HIGH",
                "agent": "CIO",
                "issue": f"{cio_integrations['unhealthy']} system integrations failing",
                "action": "CIO restarting failed services",
            })
        
        return {
            "timestamp": time.time(),
            "cfo_report": {
                "revenue": str(cfo_report.revenue) if cfo_report else "N/A",
                "profit": str(cfo_report.profit) if cfo_report else "N/A",
                "runway_days": cfo_report.runway_days if cfo_report else 0,
            },
            "cto_health": cto_health,
            "coo_metrics": {
                "rides_completed": coo_metrics.rides_completed if coo_metrics else 0,
                "rider_satisfaction": coo_metrics.rider_satisfaction if coo_metrics else 0,
            },
            "cmo_report": cmo_report,
            "clo_compliance": clo_compliance,
            "cso_forecast": {
                "confidence": cso_forecast.get("confidence") if cso_forecast else 0,
                "critical_events": len([e for e in cso_forecast.get("timeline", []) if e.get("impact") == "CRITICAL"]) if cso_forecast else 0,
            } if cso_forecast else None,
            "chro_drivers": {
                "total_drivers": chro_drivers.total_drivers if chro_drivers else 0,
                "churn_rate": chro_drivers.churn_rate if chro_drivers else 0,
                "satisfaction": chro_drivers.satisfaction_score if chro_drivers else 0,
            } if chro_drivers else None,
            "cdo_data": cdo_data,
            "cro_risks": cro_risks,
            "cio_integrations": cio_integrations,
            "issues": issues,
            "total_issues": len(issues),
        }

    def _save_decision(self, decision: ExecutiveDecision) -> None:
        """
        Save executive decision.
        """
        record = {
            "decision_id": decision.decision_id,
            "decision_type": decision.decision_type,
            "initiated_by": decision.initiated_by,
            "consulted_agents": decision.consulted_agents,
            "recommendation": decision.recommendation,
            "requires_chairman": decision.requires_chairman,
            "created_at": decision.created_at,
        }
        
        self._decisions.append(record)
        
        if len(self._decisions) > 1000:
            self._decisions = self._decisions[-1000:]
        
        self._decisions_path.parent.mkdir(parents=True, exist_ok=True)
        self._decisions_path.write_text(json.dumps(self._decisions, indent=2), encoding="utf-8")

    def _load_decisions(self) -> None:
        """
        Load decision history.
        """
        if self._decisions_path.exists():
            try:
                self._decisions = json.loads(self._decisions_path.read_text(encoding="utf-8"))
            except Exception:
                self._decisions = []

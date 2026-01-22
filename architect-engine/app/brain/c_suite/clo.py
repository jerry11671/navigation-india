from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig
from app.brain.compliance_engine import ComplianceEngine
from app.brain.auditor import AuditorAgent


@dataclass
class LegalRisk:
    risk_id: str
    risk_type: str
    severity: str
    description: str
    mitigation: str
    status: str


class CLO:
    """
    Chief Legal Officer - The Guardian
    
    Responsibilities:
    - Regulatory compliance monitoring
    - Legal risk assessment
    - Contract review
    - Dispute resolution
    - Compliance Engine coordination
    - Policy updates
    - Government relations
    - Intellectual property protection
    
    Autonomous Actions:
    - Compliance monitoring
    - Auto-deploy compliance fixes (via Compliance Engine)
    - Legal risk alerts
    - Contract template updates
    
    Requires CEO Approval:
    - Litigation decisions
    - Major policy changes
    - Government negotiations
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[3]
        self._risks_path = base_dir / "legal_risks.json"
        self._risks: List[Dict[str, Any]] = []
        self.compliance_engine = ComplianceEngine(config=config)
        self.auditor = AuditorAgent(config=config)
        self._load_risks()

    async def monitor_compliance(self) -> Dict[str, Any]:
        """
        Monitor regulatory compliance status.
        
        CLO's primary responsibility: Ensure legal compliance.
        """
        print("⚖️ CLO: Monitoring compliance...")
        
        pending_compliance = self.compliance_engine.get_pending_compliance()
        
        # Check for critical compliance issues
        critical = [r for r in pending_compliance if r.severity == "CRITICAL"]
        
        if critical:
            print(f"🚨 CLO: {len(critical)} CRITICAL compliance issues detected")
            for rule in critical:
                if rule.auto_fixable:
                    print(f"   Auto-fixing: {rule.regulation_name}")
                    await self.compliance_engine.auto_fix_compliance(rule_id=rule.rule_id)
        
        return {
            "total_pending": len(pending_compliance),
            "critical": len(critical),
            "auto_fixable": len([r for r in pending_compliance if r.auto_fixable]),
            "requires_manual_review": len([r for r in pending_compliance if not r.auto_fixable]),
        }

    def assess_legal_risk(self, *, action: Dict[str, Any]) -> LegalRisk:
        """
        Assess legal risk of a proposed action.
        
        Returns risk assessment with mitigation strategy.
        """
        action_type = action.get("type", "")
        
        # Risk assessment patterns
        if "pricing" in action_type.lower():
            if action.get("surge_multiplier", 1.0) > 3.0:
                return LegalRisk(
                    risk_id=f"risk_{int(time.time())}",
                    risk_type="PRICING_REGULATION",
                    severity="MEDIUM",
                    description="Surge > 3x may trigger price gouging regulations",
                    mitigation="Cap surge at 3x or obtain legal clearance for higher multipliers",
                    status="ACTIVE",
                )
        
        # Default: Low risk
        return LegalRisk(
            risk_id=f"risk_{int(time.time())}",
            risk_type="GENERAL",
            severity="LOW",
            description="No significant legal risks identified",
            mitigation="Proceed with standard compliance monitoring",
            status="CLEARED",
        )

    def _load_risks(self) -> None:
        """
        Load legal risks from disk.
        """
        if self._risks_path.exists():
            try:
                self._risks = json.loads(self._risks_path.read_text(encoding="utf-8"))
            except Exception:
                self._risks = []

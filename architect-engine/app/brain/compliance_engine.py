from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig
from app.services.forge import Forge
from app.brain.auditor import AuditorAgent


@dataclass
class ComplianceRule:
    rule_id: str
    regulation_name: str
    requirement: str
    affected_services: List[str]
    deadline: Optional[float]
    severity: str
    auto_fixable: bool


@dataclass
class ComplianceFix:
    fix_id: str
    rule_id: str
    file_path: str
    fix_description: str
    code_changes: str
    deployed: bool
    deployed_at: Optional[float]


class ComplianceEngine:
    """
    Autonomous Compliance Engine
    
    Level 6 Autonomy: Auto-review regulations, generate code fixes, deploy compliance updates.
    
    Capabilities:
    - Monitor regulatory changes
    - Identify compliance gaps
    - Generate code fixes automatically
    - Deploy fixes without human intervention (within safety bounds)
    - Report actions to chairman
    
    Safety: Only deploys fixes for known compliance patterns. Complex changes require approval.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._compliance_rules_path = base_dir / "compliance_rules.json"
        self._compliance_fixes_path = base_dir / "compliance_fixes.json"
        self._compliance_rules: List[ComplianceRule] = []
        self._compliance_fixes: List[ComplianceFix] = []
        self.forge = Forge()
        self.auditor = AuditorAgent(config=config)
        self._load_data()

    def review_regulation(
        self, *, regulation: Dict[str, Any]
    ) -> Optional[ComplianceRule]:
        """
        Autonomous review of new regulation.
        
        Determines if regulation requires code changes.
        """
        regulation_name = regulation.get("name", "")
        requirement = regulation.get("requirement", "")
        deadline = regulation.get("deadline_timestamp")
        severity = regulation.get("severity", "MEDIUM")

        # Identify affected services
        affected_services = self._identify_affected_services(requirement)

        # Determine if auto-fixable
        auto_fixable = self._is_auto_fixable(requirement)

        rule = ComplianceRule(
            rule_id=f"rule_{int(time.time())}",
            regulation_name=regulation_name,
            requirement=requirement,
            affected_services=affected_services,
            deadline=deadline,
            severity=severity,
            auto_fixable=auto_fixable,
        )

        self._compliance_rules.append(rule)
        self._save_compliance_rules()

        print(f"⚖️ Compliance Engine: New regulation reviewed")
        print(f"   Regulation: {regulation_name}")
        print(f"   Affected services: {affected_services}")
        print(f"   Auto-fixable: {auto_fixable}")

        return rule

    async def auto_fix_compliance(self, *, rule_id: str) -> Optional[ComplianceFix]:
        """
        Automatically generate and deploy compliance fix.
        
        Level 6 Autonomy: Deploys fixes for known patterns without human approval.
        
        CRITICAL: Now includes external verification via Auditor Agent.
        The Echo Chamber is broken - we verify portal acceptance.
        """
        rule = self._get_rule(rule_id)
        if not rule:
            return None

        if not rule.auto_fixable:
            print(f"⚠️ Compliance Engine: Rule {rule_id} not auto-fixable. Requires manual review.")
            return None

        # Generate fix based on requirement pattern
        fix = self._generate_fix(rule)
        if not fix:
            return None

        # Deploy fix autonomously
        success = self._deploy_fix(fix)

        if success:
            fix.deployed = True
            fix.deployed_at = time.time()
            self._compliance_fixes.append(fix)
            self._save_compliance_fixes()

            print(f"✅ Compliance Engine: Auto-deployed fix for {rule.regulation_name}")
            print(f"   File: {fix.file_path}")
            print(f"   Description: {fix.fix_description}")
            
            # CRITICAL: Verify external acceptance via Auditor Agent
            print(f"🔍 Initiating external verification...")
            
            verification = await self.auditor.verify_compliance_fix(
                compliance_fix_id=fix.fix_id,
                fix_details={
                    "regulation_name": rule.regulation_name,
                    "fix_type": fix.fix_description,
                    "requirement": rule.requirement,
                }
            )
            
            if verification.status == "REJECTED":
                print(f"❌ CRITICAL: Portal rejected compliance fix!")
                print(f"   Error: {verification.error}")
                print(f"   Rolling back deployment...")
                
                # Rollback the fix
                self.forge.rollback(fix.file_path)
                fix.deployed = False
                self._save_compliance_fixes()
                
                return None
            
            elif verification.status == "UNVERIFIED":
                print(f"⚠️ WARNING: Could not verify portal acceptance")
                print(f"   Error: {verification.error}")
                print(f"   Fix deployed but unverified. Manual verification required.")
            
            else:
                print(f"✅ External verification PASSED. Compliance confirmed by portal.")

            return fix

        return None

    def _identify_affected_services(self, requirement: str) -> List[str]:
        """
        Identify which services are affected by the regulation.
        """
        affected = []

        # Pattern matching for common regulatory areas
        if any(word in requirement.lower() for word in ["tax", "gst", "tds"]):
            affected.append("treasurer-service")

        if any(word in requirement.lower() for word in ["driver", "payout", "earnings"]):
            affected.append("treasurer-service")
            affected.append("negotiator-engine")

        if any(word in requirement.lower() for word in ["data", "privacy", "gdpr", "personal"]):
            affected.extend(["identity-service", "support-service"])

        if any(word in requirement.lower() for word in ["payment", "transaction", "financial"]):
            affected.append("treasurer-service")

        return list(set(affected))

    def _is_auto_fixable(self, requirement: str) -> bool:
        """
        Determine if requirement can be auto-fixed with known patterns.
        
        Auto-fixable patterns:
        - Tax rate changes
        - Data retention period updates
        - Logging/audit requirements
        - Simple configuration changes
        
        NOT auto-fixable:
        - Business logic changes
        - New feature requirements
        - Complex architectural changes
        """
        auto_fixable_patterns = [
            r"tax rate.*\d+%",
            r"gst.*\d+%",
            r"data retention.*\d+ (days|months|years)",
            r"log.*\d+ (days|months)",
            r"audit.*required",
            r"timeout.*\d+ seconds",
        ]

        for pattern in auto_fixable_patterns:
            if re.search(pattern, requirement.lower()):
                return True

        return False

    def _generate_fix(self, rule: ComplianceRule) -> Optional[ComplianceFix]:
        """
        Generate code fix for compliance rule.
        """
        # Tax rate change pattern
        if "tax rate" in rule.requirement.lower() or "gst" in rule.requirement.lower():
            return self._generate_tax_rate_fix(rule)

        # Data retention pattern
        if "data retention" in rule.requirement.lower():
            return self._generate_data_retention_fix(rule)

        # Audit logging pattern
        if "audit" in rule.requirement.lower() and "log" in rule.requirement.lower():
            return self._generate_audit_logging_fix(rule)

        return None

    def _generate_tax_rate_fix(self, rule: ComplianceRule) -> Optional[ComplianceFix]:
        """
        Generate fix for tax rate changes.
        """
        # Extract new rate from requirement
        match = re.search(r"(\d+(?:\.\d+)?)%", rule.requirement)
        if not match:
            return None

        new_rate = float(match.group(1)) / 100.0

        # Target file (example)
        target_file = "Maps-backend/shared/fee_controller.py"

        fix_description = f"Update tax rate to {new_rate*100}% per {rule.regulation_name}"

        # Generate code change (simplified - in production, this would be more sophisticated)
        code_changes = f"""
# Compliance fix for {rule.regulation_name}
# Auto-generated by Compliance Engine

# Update tax rate constant
TAX_RATE = {new_rate}  # Updated per {rule.regulation_name}
"""

        return ComplianceFix(
            fix_id=f"fix_{int(time.time())}",
            rule_id=rule.rule_id,
            file_path=target_file,
            fix_description=fix_description,
            code_changes=code_changes,
            deployed=False,
            deployed_at=None,
        )

    def _generate_data_retention_fix(self, rule: ComplianceRule) -> Optional[ComplianceFix]:
        """
        Generate fix for data retention policy changes.
        """
        # Extract retention period
        match = re.search(r"(\d+)\s+(days|months|years)", rule.requirement.lower())
        if not match:
            return None

        period = int(match.group(1))
        unit = match.group(2)

        # Convert to days
        if unit == "months":
            period_days = period * 30
        elif unit == "years":
            period_days = period * 365
        else:
            period_days = period

        target_file = "identity-service/app/core/config.py"

        fix_description = f"Update data retention to {period} {unit} per {rule.regulation_name}"

        code_changes = f"""
# Compliance fix for {rule.regulation_name}
# Auto-generated by Compliance Engine

# Update data retention period
DATA_RETENTION_DAYS = {period_days}  # {period} {unit} per {rule.regulation_name}
"""

        return ComplianceFix(
            fix_id=f"fix_{int(time.time())}",
            rule_id=rule.rule_id,
            file_path=target_file,
            fix_description=fix_description,
            code_changes=code_changes,
            deployed=False,
            deployed_at=None,
        )

    def _generate_audit_logging_fix(self, rule: ComplianceRule) -> Optional[ComplianceFix]:
        """
        Generate fix for audit logging requirements.
        """
        target_file = "support-service/app/core/audit.py"

        fix_description = f"Enable audit logging per {rule.regulation_name}"

        code_changes = f"""
# Compliance fix for {rule.regulation_name}
# Auto-generated by Compliance Engine

# Enable audit logging
AUDIT_LOGGING_ENABLED = True  # Required by {rule.regulation_name}
AUDIT_RETENTION_DAYS = 365  # Minimum 1 year retention
"""

        return ComplianceFix(
            fix_id=f"fix_{int(time.time())}",
            rule_id=rule.rule_id,
            file_path=target_file,
            fix_description=fix_description,
            code_changes=code_changes,
            deployed=False,
            deployed_at=None,
        )

    def _deploy_fix(self, fix: ComplianceFix) -> bool:
        """
        Deploy compliance fix using Forge.
        
        Safety: Only deploys simple configuration changes.
        Complex changes are flagged for manual review.
        """
        try:
            # Read current file
            file_path = Path(fix.file_path)
            if not file_path.exists():
                print(f"⚠️ File not found: {fix.file_path}")
                return False

            current_code = file_path.read_text(encoding="utf-8")

            # Append compliance fix (simplified - in production, use proper code patching)
            new_code = current_code + "\n\n" + fix.code_changes

            # Deploy via Forge
            success = self.forge.deploy_supreme_code(str(file_path), new_code)

            if success:
                print(f"✅ Deployed compliance fix to {fix.file_path}")
                return True

            return False

        except Exception as e:
            print(f"❌ Failed to deploy fix: {e}")
            return False

    def _get_rule(self, rule_id: str) -> Optional[ComplianceRule]:
        """
        Get compliance rule by ID.
        """
        for rule in self._compliance_rules:
            if rule.rule_id == rule_id:
                return rule
        return None

    def get_pending_compliance(self) -> List[ComplianceRule]:
        """
        Get compliance rules that haven't been fixed yet.
        """
        fixed_rule_ids = {fix.rule_id for fix in self._compliance_fixes if fix.deployed}
        return [rule for rule in self._compliance_rules if rule.rule_id not in fixed_rule_ids]

    def _load_data(self) -> None:
        """
        Load compliance rules and fixes.
        """
        if self._compliance_rules_path.exists():
            try:
                data = json.loads(self._compliance_rules_path.read_text(encoding="utf-8"))
                self._compliance_rules = [
                    ComplianceRule(
                        rule_id=r["rule_id"],
                        regulation_name=r["regulation_name"],
                        requirement=r["requirement"],
                        affected_services=r["affected_services"],
                        deadline=r.get("deadline"),
                        severity=r["severity"],
                        auto_fixable=r["auto_fixable"],
                    )
                    for r in data
                ]
            except Exception:
                self._compliance_rules = []

        if self._compliance_fixes_path.exists():
            try:
                data = json.loads(self._compliance_fixes_path.read_text(encoding="utf-8"))
                self._compliance_fixes = [
                    ComplianceFix(
                        fix_id=f["fix_id"],
                        rule_id=f["rule_id"],
                        file_path=f["file_path"],
                        fix_description=f["fix_description"],
                        code_changes=f["code_changes"],
                        deployed=f["deployed"],
                        deployed_at=f.get("deployed_at"),
                    )
                    for f in data
                ]
            except Exception:
                self._compliance_fixes = []

    def _save_compliance_rules(self) -> None:
        """
        Save compliance rules to disk.
        """
        data = [
            {
                "rule_id": r.rule_id,
                "regulation_name": r.regulation_name,
                "requirement": r.requirement,
                "affected_services": r.affected_services,
                "deadline": r.deadline,
                "severity": r.severity,
                "auto_fixable": r.auto_fixable,
            }
            for r in self._compliance_rules
        ]

        self._compliance_rules_path.parent.mkdir(parents=True, exist_ok=True)
        self._compliance_rules_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _save_compliance_fixes(self) -> None:
        """
        Save compliance fixes to disk.
        """
        data = [
            {
                "fix_id": f.fix_id,
                "rule_id": f.rule_id,
                "file_path": f.file_path,
                "fix_description": f.fix_description,
                "code_changes": f.code_changes,
                "deployed": f.deployed,
                "deployed_at": f.deployed_at,
            }
            for f in self._compliance_fixes
        ]

        self._compliance_fixes_path.parent.mkdir(parents=True, exist_ok=True)
        self._compliance_fixes_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

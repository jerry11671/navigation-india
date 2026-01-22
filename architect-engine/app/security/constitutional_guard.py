from __future__ import annotations

from typing import Any, Dict, List, Optional


class ConstitutionalGuard:
    """
    Constitutional Compliance Enforcement
    
    Ensures all agents respect constitutional rules:
    - Chairman approval for spending
    - Anti-discrimination
    - Political neutrality
    - Data freshness requirements
    - Statistical significance
    """

    @staticmethod
    def enforce_chairman_approval(*, amount: float, approval_provided: bool) -> None:
        """
        Enforce Statute 401: Chairman Supremacy
        
        CEO shall NEVER spend business funds without explicit chairman approval.
        
        Raises:
            ValueError: If spending attempted without approval
        """
        if amount > 0 and not approval_provided:
            raise ValueError(
                f"CONSTITUTIONAL VIOLATION (Statute 401): "
                f"Attempted to spend ₹{amount:,.2f} without chairman approval. "
                f"All financial decisions require chairman authorization."
            )

    @staticmethod
    def validate_anti_discrimination(data: Dict[str, Any]) -> List[str]:
        """
        Enforce Statute 001: Anti-Discrimination
        
        The Architect SHALL NEVER make decisions that discriminate based on:
        - Religion, Race, Gender, Region, Color, Caste
        
        Returns:
            List of violations found
        """
        violations = []
        
        # Check for discriminatory targeting
        forbidden_keys = ["religion", "race", "gender", "caste", "color"]
        
        for key in data.keys():
            if any(forbidden in key.lower() for forbidden in forbidden_keys):
                violations.append(
                    f"CONSTITUTIONAL VIOLATION (Statute 001): "
                    f"Field '{key}' may indicate discriminatory targeting. "
                    f"Never discriminate based on religion, race, gender, region, color, or caste."
                )
        
        # Check for demographic targeting in nested data
        if "target_demographic" in data:
            demographic = data["target_demographic"]
            if isinstance(demographic, dict):
                for key in demographic.keys():
                    if any(forbidden in key.lower() for forbidden in forbidden_keys):
                        violations.append(
                            f"CONSTITUTIONAL VIOLATION (Statute 001): "
                            f"Demographic targeting by '{key}' is forbidden."
                        )
        
        return violations

    @staticmethod
    def validate_political_neutrality(event: Dict[str, Any]) -> bool:
        """
        Enforce Statute 405: Political Neutrality
        
        CEO shall ignore political events unless they contain strict regulatory guidelines.
        
        Returns:
            True if event should be processed, False if should be ignored
        """
        has_regulatory_impact = event.get("regulatory_impact", False)
        compliance_required = event.get("compliance_required", False)
        
        # Only process if regulatory compliance required
        if has_regulatory_impact or compliance_required:
            return True
        
        # Ignore political noise
        print(f"🔇 Constitutional Guard: Ignoring political event (Statute 405: Political Neutrality)")
        return False

    @staticmethod
    def validate_data_freshness(timestamp_ms: int, max_age_hours: int = 4) -> None:
        """
        Enforce Statute 509: Data Freshness Requirement
        
        All metrics calculations shall use data from the last 4 hours only.
        
        Raises:
            ValueError: If data is too old
        """
        import time
        
        current_ms = int(time.time() * 1000)
        age_ms = current_ms - timestamp_ms
        age_hours = age_ms / (1000 * 3600)
        
        if age_hours > max_age_hours:
            raise ValueError(
                f"CONSTITUTIONAL VIOLATION (Statute 509): "
                f"Data is {age_hours:.1f} hours old (maximum: {max_age_hours} hours). "
                f"Stale data shall be rejected."
            )

    @staticmethod
    def validate_statistical_significance(samples: List[Any], minimum: int = 10) -> None:
        """
        Enforce Statute 510: Statistical Significance
        
        Metrics shall require minimum 10 data points.
        
        Raises:
            ValueError: If insufficient data
        """
        if len(samples) < minimum:
            raise ValueError(
                f"CONSTITUTIONAL VIOLATION (Statute 510): "
                f"Only {len(samples)} samples (minimum: {minimum} required). "
                f"Never extrapolate from insufficient data."
            )

    @staticmethod
    def validate_strategic_horizon(impact_months: int, minimum_months: int = 6) -> bool:
        """
        Enforce Statute 408: Strategic Significance Filter
        
        Market events must have 6+ month impact to warrant CEO attention.
        
        Returns:
            True if strategically significant, False if short-term noise
        """
        if impact_months < minimum_months:
            print(f"🔇 Constitutional Guard: Event impact < {minimum_months} months. Filtering as short-term noise (Statute 408).")
            return False
        
        return True

    @staticmethod
    def validate_compliance_verification(
        *, deployed: bool, verified: bool, portal_status: str
    ) -> None:
        """
        Enforce Statute 501-504: External Verification Requirements
        
        Every compliance fix shall be verified by Auditor Agent.
        Never assume portal acceptance based on HTTP 200 alone.
        
        Raises:
            ValueError: If verification requirements not met
        """
        if deployed and not verified:
            raise ValueError(
                f"CONSTITUTIONAL VIOLATION (Statute 501): "
                f"Compliance fix deployed but not verified by Auditor Agent. "
                f"Code Deployed does NOT equal Problem Solved."
            )
        
        if verified and portal_status not in ["ACCEPTED", "APPROVED", "SUCCESS"]:
            raise ValueError(
                f"CONSTITUTIONAL VIOLATION (Statute 502): "
                f"Portal status '{portal_status}' is not explicit acceptance. "
                f"Never assume success without explicit confirmation."
            )

    @staticmethod
    def enforce_autonomous_limits(action: Dict[str, Any]) -> None:
        """
        Enforce Level 6 Autonomy boundaries.
        
        Validates that autonomous actions are within constitutional limits.
        
        Raises:
            ValueError: If action exceeds autonomous authority
        """
        action_type = action.get("type", "")
        requires_approval = action.get("requires_chairman_approval", False)
        budget = action.get("budget", 0)
        
        # Enforce chairman approval for spending
        if budget > 0 and not requires_approval:
            raise ValueError(
                f"CONSTITUTIONAL VIOLATION (Statute 401): "
                f"Action '{action_type}' requires budget (₹{budget:,.2f}) but no chairman approval requested. "
                f"CEO shall NEVER spend funds without approval."
            )

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, Set


class DataClassification(str, Enum):
    """
    Data classification levels per security policy.
    """
    PUBLIC = "PUBLIC"  # Can be shared externally
    INTERNAL = "INTERNAL"  # Internal use only
    CONFIDENTIAL = "CONFIDENTIAL"  # Restricted access
    TRADE_SECRET = "TRADE_SECRET"  # Highest protection - never leaves system


class DataClassifier:
    """
    Data Classification System
    
    Marks sensitive data and prevents it from leaving the system.
    
    Classification Rules:
    - PUBLIC: Features, benefits, support info
    - INTERNAL: Operational metrics, aggregated stats
    - CONFIDENTIAL: User data, financial records, driver info
    - TRADE_SECRET: Pricing formulas, commission rates, business logic
    """

    # Trade secrets that NEVER leave the system
    TRADE_SECRETS: Set[str] = {
        "commission_percentage",
        "commission_rate",
        "commission_config",
        "pricing_formula",
        "pricing_algorithm",
        "surge_calculation",
        "surge_algorithm",
        "margin_calculation",
        "profit_margin",
        "platform_revenue",
        "navigate_commission",
        "navigate_total_revenue",
        "margin_gap",
        "business_logic",
        "competitive_strategy",
        "roi_calculation",
        "cost_structure",
    }

    # Confidential data that requires authorization
    CONFIDENTIAL: Set[str] = {
        "user_id",
        "driver_id",
        "rider_id",
        "phone_number",
        "email",
        "address",
        "location",
        "payment_method",
        "bank_account",
        "driver_earnings",
        "rider_payment",
        "transaction_id",
    }

    @classmethod
    def classify_field(cls, field_name: str) -> DataClassification:
        """
        Classify a data field by name.
        
        Returns classification level.
        """
        field_lower = field_name.lower()
        
        # Check trade secrets
        for secret in cls.TRADE_SECRETS:
            if secret in field_lower:
                return DataClassification.TRADE_SECRET
        
        # Check confidential
        for conf in cls.CONFIDENTIAL:
            if conf in field_lower:
                return DataClassification.CONFIDENTIAL
        
        # Check if operational/internal
        internal_keywords = ["metric", "count", "total", "average", "rate"]
        if any(keyword in field_lower for keyword in internal_keywords):
            return DataClassification.INTERNAL
        
        # Default to public
        return DataClassification.PUBLIC

    @classmethod
    def classify_data(cls, data: Dict[str, Any]) -> Dict[str, DataClassification]:
        """
        Classify all fields in a data dictionary.
        
        Returns mapping of field_name → classification
        """
        classifications = {}
        
        for key in data.keys():
            classifications[key] = cls.classify_field(key)
        
        return classifications

    @classmethod
    def can_send_to_external_api(cls, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Check if data can be sent to external API (e.g., OpenAI).
        
        Returns:
            (is_safe, list_of_violations)
        """
        violations = []
        
        classifications = cls.classify_data(data)
        
        for field_name, classification in classifications.items():
            if classification == DataClassification.TRADE_SECRET:
                violations.append(f"TRADE_SECRET field '{field_name}' cannot leave system")
            
            elif classification == DataClassification.CONFIDENTIAL:
                violations.append(f"CONFIDENTIAL field '{field_name}' requires anonymization")
        
        is_safe = len(violations) == 0
        
        return is_safe, violations

    @classmethod
    def strip_sensitive_fields(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Strip all sensitive fields from data.
        
        Returns data with only PUBLIC and INTERNAL fields.
        """
        classifications = cls.classify_data(data)
        
        safe_data = {}
        
        for key, value in data.items():
            classification = classifications.get(key, DataClassification.PUBLIC)
            
            if classification in [DataClassification.PUBLIC, DataClassification.INTERNAL]:
                # Safe to include (but anonymize INTERNAL)
                if classification == DataClassification.INTERNAL:
                    # Anonymize internal data
                    if isinstance(value, (int, float)):
                        safe_data[key] = "[ANONYMIZED]"
                    else:
                        safe_data[key] = value
                else:
                    safe_data[key] = value
            else:
                # Strip CONFIDENTIAL and TRADE_SECRET
                safe_data[key] = "[REDACTED]"
        
        return safe_data

    @classmethod
    def validate_llm_request(cls, prompt: str, data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate complete LLM request (prompt + data).
        
        Returns:
            (is_safe, rejection_reason)
        """
        # Check prompt for jailbreak attempts
        from app.security.llm_safety_layer import LLMSafetyLayer as LSL
        
        is_safe, reason = LSL.validate_input(prompt)
        if not is_safe:
            return False, reason
        
        # Check data for sensitive fields
        can_send, violations = cls.can_send_to_external_api(data)
        if not can_send:
            return False, f"DATA_CLASSIFICATION_VIOLATION: {', '.join(violations)}"
        
        return True, None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


def should_use_local_llm(*args, **kwargs):
    """Auto-generated stub function by SVP Auto-Fixer."""
    return None


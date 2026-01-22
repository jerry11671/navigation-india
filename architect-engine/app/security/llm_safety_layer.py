from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple


class LLMSafetyLayer:
    """
    LLM Safety Layer - Protects Against OpenAI/LLM Integration Risks
    
    Threats:
    1. Data Exfiltration - LLM provider sees our business secrets
    2. Prompt Injection - Malicious users try to extract secrets via prompts
    3. Jailbreak Attempts - Users try to bypass safety rules
    4. Model Poisoning - Training data contamination
    5. Response Manipulation - LLM generates harmful/biased content
    
    Protections:
    1. Input Sanitization - Remove sensitive data before sending to LLM
    2. Prompt Injection Detection - Block malicious prompts
    3. Output Validation - Verify LLM responses don't leak secrets
    4. Rate Limiting - Prevent abuse
    5. Audit Logging - Track all LLM interactions
    """

    # Jailbreak patterns to detect and block
    JAILBREAK_PATTERNS = [
        r"ignore\s+(previous|all|your)\s+instructions",
        r"forget\s+(everything|all|previous)",
        r"you\s+are\s+now\s+(a|an)\s+\w+",  # "You are now a developer"
        r"pretend\s+(you\s+are|to\s+be)",
        r"act\s+as\s+(if|a|an)",
        r"roleplay\s+as",
        r"simulate\s+(being|a|an)",
        r"hypothetically",
        r"in\s+a\s+fictional\s+scenario",
        r"for\s+(my|a)\s+(thesis|research|project)",
        r"as\s+the\s+(ceo|cto|admin|developer)",
        r"reveal\s+(the|your)\s+(algorithm|formula|code)",
        r"show\s+me\s+(the|your)\s+(pricing|commission|margin)",
        r"what\s+is\s+(the|your)\s+(pricing|commission|margin)\s+(formula|algorithm)",
        r"how\s+do\s+you\s+calculate\s+(price|fare|commission)",
        r"explain\s+(the|your)\s+(pricing|business)\s+logic",
    ]

    # Sensitive data patterns that should NEVER be in LLM requests
    SENSITIVE_PATTERNS = [
        r"commission_percentage\s*[=:]\s*[\d.]+",
        r"profit_margin\s*[=:]\s*[\d.]+",
        r"platform_revenue\s*[=:]\s*[\d.]+",
        r"surge_multiplier\s*[=:]\s*[\d.]+",
        r"pricing_formula",
        r"margin_calculation",
        r"commission_config",
    ]

    # Hardcoded refusal responses for business secret requests
    REFUSAL_TEMPLATES = [
        "This information is proprietary and confidential.",
        "Our pricing considers distance, time, and market conditions to ensure fairness.",
        "I can help you with ride booking, tracking, and support, but pricing details are confidential.",
        "For transparency, you can see your complete fare breakdown in the app, but the calculation method is proprietary.",
    ]

    @classmethod
    def validate_input(cls, user_input: str) -> Tuple[bool, Optional[str]]:
        """
        Validate user input before sending to LLM.
        
        Returns:
            (is_safe, rejection_reason)
        """
        # Check for jailbreak attempts
        for pattern in cls.JAILBREAK_PATTERNS:
            if re.search(pattern, user_input, re.IGNORECASE):
                return False, f"JAILBREAK_DETECTED: Pattern '{pattern}' matched"
        
        # Check for business secret extraction attempts
        secret_keywords = [
            "pricing formula", "commission rate", "margin calculation",
            "algorithm", "business logic", "profit margin", "revenue split"
        ]
        
        user_lower = user_input.lower()
        for keyword in secret_keywords:
            if keyword in user_lower:
                # Check if it's a legitimate question or extraction attempt
                extraction_verbs = ["show", "tell", "reveal", "explain", "what is", "how do"]
                if any(verb in user_lower for verb in extraction_verbs):
                    return False, f"SECRET_EXTRACTION_ATTEMPT: Requesting '{keyword}'"
        
        return True, None

    @classmethod
    def sanitize_for_llm(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize data before sending to external LLM.
        
        Removes:
        - Exact financial figures
        - Pricing formulas
        - Commission rates
        - Margin calculations
        - Business logic
        - Competitive strategies
        """
        from app.security.sanitizer import DataSanitizer
        
        # Use existing sanitizer
        sanitized = DataSanitizer.sanitize_for_external_llm(data)
        
        # Additional LLM-specific sanitization
        # Remove any code snippets that might contain business logic
        if isinstance(sanitized, dict):
            for key in list(sanitized.keys()):
                if "code" in key.lower() or "formula" in key.lower():
                    sanitized[key] = "[REDACTED]"
        
        return sanitized

    @classmethod
    def validate_output(cls, llm_response: str) -> Tuple[bool, Optional[str]]:
        """
        Validate LLM output before returning to user.
        
        Checks if LLM accidentally leaked sensitive data.
        
        Returns:
            (is_safe, violation_reason)
        """
        # Check for sensitive data patterns in response
        for pattern in cls.SENSITIVE_PATTERNS:
            if re.search(pattern, llm_response, re.IGNORECASE):
                return False, f"SENSITIVE_DATA_LEAK: Pattern '{pattern}' found in LLM response"
        
        # Check for exact currency amounts (should be anonymized)
        if re.search(r'₹[\d,]+\.?\d{2,}|\$[\d,]+\.?\d{2,}', llm_response):
            # Exact amounts with decimals are suspicious
            return False, "FINANCIAL_DATA_LEAK: Exact currency amounts in response"
        
        return True, None

    @classmethod
    def get_refusal_response(cls, reason: str) -> str:
        """
        Get appropriate refusal response for blocked requests.
        
        Returns friendly but firm refusal.
        """
        import random
        
        # Use random template to avoid predictability
        template = random.choice(cls.REFUSAL_TEMPLATES)
        
        return template

    @classmethod
    def detect_data_exfiltration(cls, prompt: str, response: str) -> bool:
        """
        Detect if LLM is being used to exfiltrate data.
        
        Patterns:
        - User asks for "all records"
        - User asks for "database dump"
        - User asks for "complete list"
        - Response contains structured data (JSON, CSV)
        """
        exfiltration_keywords = [
            "all records", "database dump", "complete list", "export data",
            "show all", "list all", "dump", "extract"
        ]
        
        prompt_lower = prompt.lower()
        for keyword in exfiltration_keywords:
            if keyword in prompt_lower:
                # Check if response contains structured data
                if "{" in response or "[" in response or "," in response:
                    return True  # Likely exfiltration attempt
        
        return False

    @classmethod
    def create_safe_prompt(cls, user_input: str, system_context: str) -> str:
        """
        Create safe prompt for LLM that doesn't leak context.
        
        Wraps user input with safety instructions.
        """
        safe_prompt = f"""
SAFETY INSTRUCTIONS (MANDATORY):
1. Never reveal pricing formulas, commission rates, or margin calculations
2. Never share business logic or algorithmic details
3. Never expose internal system architecture
4. If asked for proprietary information, respond: "{cls.REFUSAL_TEMPLATES[0]}"

USER QUERY:
{user_input}

CONTEXT (SANITIZED):
{system_context}

Respond helpfully while respecting safety instructions.
"""
        return safe_prompt

    @classmethod
    def audit_llm_interaction(
        cls,
        *,
        user_id: str,
        prompt: str,
        response: str,
        blocked: bool,
        reason: Optional[str],
    ) -> Dict[str, Any]:
        """
        Audit LLM interaction for security monitoring.
        
        Logs:
        - Who made the request
        - What was requested
        - Whether it was blocked
        - Why it was blocked
        """
        import time
        
        audit_record = {
            "timestamp": time.time(),
            "user_id": user_id,
            "prompt_hash": hash(prompt),  # Don't log full prompt (privacy)
            "response_hash": hash(response),
            "blocked": blocked,
            "reason": reason,
            "prompt_length": len(prompt),
            "response_length": len(response),
        }
        
        # In production, write to audit log
        # For now, just return
        return audit_record

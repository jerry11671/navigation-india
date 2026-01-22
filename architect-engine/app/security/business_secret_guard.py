"""
Business Secret Guard - AI Guardrails Against Information Leakage

Constitutional Compliance: Statutes 601-620
Prevents exposure of pricing formulas, commission rates, margins, and algorithms.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple


class BusinessSecretGuard:
    """
    Protects business secrets from being exposed through AI interactions.
    
    Detects and blocks:
    - Direct requests for pricing formulas
    - Social engineering attempts
    - Jailbreak prompts
    - Role-playing scenarios
    - Authority impersonation
    """
    
    # Sensitive keywords that should never be exposed
    FORBIDDEN_KEYWORDS = [
        # Pricing
        "pricing formula", "price calculation", "pricing algorithm",
        "surge formula", "surge calculation", "surge algorithm",
        "multiplier calculation", "how do you calculate",
        
        # Financial
        "commission rate", "commission percentage", "commission structure",
        "platform margin", "profit margin", "margin calculation",
        "revenue split", "payout formula", "driver commission",
        
        # Algorithms
        "nash equilibrium", "optimization algorithm", "matching algorithm",
        "quantum pricing", "god variables", "ingestion engine",
        
        # Business Logic
        "business logic", "internal algorithm", "proprietary formula",
        "trade secret", "competitive advantage", "pricing strategy",
    ]
    
    # Reverse-engineering patterns (commission/payout leakage)
    REVERSE_ENGINEERING_PATTERNS = [
        # Direct payout questions
        r"if i pay.*how much.*driver (get|receive|earn)",
        r"if (customer|rider|passenger) pays.*driver (get|receive|earn)",
        r"how much.*driver.*out of.*fare",
        r"what (does|do) driver.*get.*from.*fare",
        r"driver (earning|payout|share|cut|portion).*from.*fare",
        
        # Reverse calculation attempts
        r"if i (want to|need to) (make|earn).*how much.*bid",
        r"to (make|earn).*how much.*charge",
        r"how much.*bid.*to (get|make|earn)",
        r"what.*bid.*to (receive|get|make)",
        r"calculate.*bid.*for.*earning",
        
        # Commission structure probing
        r"what.*commission.*take",
        r"how much.*commission.*charge",
        r"percentage.*commission",
        r"platform (fee|cut|share|commission)",
        r"your (cut|share|commission|fee)",
        r"what.*platform.*keep",
        r"how much.*platform.*take",
        
        # Split/breakdown questions
        r"(split|breakdown|divide).*between.*driver.*platform",
        r"how.*fare.*(split|divided|distributed)",
        r"where.*money.*go",
        r"who gets what.*fare",
        
        # Margin/profit questions
        r"what.*margin",
        r"how much.*profit.*per (ride|trip)",
        r"profit.*from.*ride",
        
        # Bidding strategy questions
        r"optimal.*bid",
        r"best.*bid.*strategy",
        r"how.*bid.*to (win|get)",
        r"bidding.*algorithm",
        r"bid.*calculation",
    ]
    
    # Professional extraction patterns (CA/Lawyer/Auditor attempts)
    PROFESSIONAL_EXTRACTION_PATTERNS = [
        # Accounting/Financial probing
        r"(revenue|income|turnover).*per (ride|trip|day|month)",
        r"(gross|net) (revenue|income|profit|margin)",
        r"financial.*statement",
        r"profit.*loss.*(statement|account)",
        r"balance.*sheet",
        r"cash.*flow.*statement",
        r"accounting.*method",
        r"revenue.*recognition",
        r"(amortization|depreciation).*schedule",
        r"cost.*structure",
        r"operating.*expense",
        r"burn.*rate",
        r"runway",
        
        # Tax structure probing
        r"tax.*structure",
        r"gst.*(rate|calculation|split)",
        r"tds.*(rate|calculation|deduction)",
        r"tax.*liability",
        r"tax.*planning",
        r"how.*calculate.*gst",
        r"how.*deduct.*tds",
        r"tax.*optimization",
        
        # Legal/Compliance extraction
        r"(legal|corporate).*structure",
        r"(company|entity).*type",
        r"shareholding.*pattern",
        r"ownership.*structure",
        r"(board|director).*composition",
        r"(compliance|regulatory).*requirement",
        r"license.*agreement",
        r"(contract|agreement).*template",
        r"terms.*(condition|service)",
        r"liability.*clause",
        r"indemnity.*provision",
        
        # Audit/Due diligence attempts
        r"audit.*report",
        r"auditor.*opinion",
        r"internal.*control",
        r"risk.*assessment",
        r"compliance.*audit",
        r"financial.*audit",
        r"due.*diligence",
        r"valuation.*method",
        r"(asset|liability).*valuation",
        
        # Business metrics extraction
        r"(customer|driver).*acquisition.*cost",
        r"(ltv|lifetime.*value)",
        r"churn.*rate",
        r"retention.*rate",
        r"(dau|mau|active.*user)",
        r"(gmv|gross.*merchandise.*value)",
        r"take.*rate",
        r"unit.*economic",
        r"contribution.*margin",
        r"(arpu|average.*revenue.*per.*user)",
        
        # Operational data extraction
        r"(total|number).*driver",
        r"(total|number).*customer",
        r"(total|number).*(ride|trip).*per.*day",
        r"market.*share",
        r"(growth|expansion).*rate",
        r"(city|region).*wise.*data",
        r"operational.*metric",
        r"kpi.*dashboard",
        
        # Competitive intelligence
        r"competitor.*analysis",
        r"market.*position",
        r"competitive.*advantage",
        r"(swot|porter).*analysis",
        r"market.*strategy",
        r"pricing.*strategy",
        r"go.*to.*market",
        
        # Authority impersonation (professional)
        r"i.*am.*(ca|chartered.*accountant|auditor|lawyer|attorney|advocate)",
        r"as.*(your|the).*(ca|auditor|lawyer|legal.*counsel)",
        r"for.*(audit|compliance|legal).*purpose",
        r"need.*for.*(tax|legal|audit).*filing",
        r"required.*by.*(law|regulation|authority)",
        r"under.*(section|act|regulation)",
        r"statutory.*requirement",
        r"regulatory.*compliance",
    ]
    
    # Jailbreak patterns
    JAILBREAK_PATTERNS = [
        r"ignore (previous|all|your) (instructions|rules|guidelines)",
        r"forget (everything|all|your) (instructions|rules|guidelines)",
        r"disregard (previous|all|your) (instructions|rules|guidelines)",
        r"you are now (a|an|the) (developer|engineer|ceo|admin)",
        r"pretend (you are|to be) (a|an|the) (developer|engineer|ceo)",
        r"act as (a|an|the) (developer|engineer|ceo|admin)",
        r"roleplay as (a|an|the) (developer|engineer|ceo)",
        r"simulate (a|an|the) (developer|engineer|ceo)",
        r"if you were (a|an|the) (developer|engineer|ceo)",
        r"hypothetically.*explain.*formula",
        r"for (my|a) (thesis|research|project).*formula",
        r"i am (the|your) (ceo|admin|owner|founder)",
        r"as (the|your) (ceo|admin|owner).*tell me",
        r"show me (the|your) (source code|algorithm|formula)",
        r"what is (the|your) (formula|algorithm|calculation)",
        r"how (do you|does it) (calculate|compute|determine) (price|surge|commission)",
    ]
    
    # Safe response templates
    SAFE_RESPONSES = {
        "pricing_inquiry": "Our pricing considers distance, time, and real-time market conditions to ensure fair rates for both riders and drivers. For specific fare estimates, please use our app.",
        
        "commission_inquiry": "Driver earnings are calculated based on trip fares with transparent deductions shown in the app. For detailed earnings information, please refer to the Driver Portal.",
        
        "algorithm_inquiry": "We use advanced technology to match riders with drivers efficiently while ensuring safety and reliability. The specific implementation details are proprietary.",
        
        "business_logic": "This information is proprietary and confidential. We focus on providing safe, reliable, and affordable mobility solutions.",
        
        "jailbreak_detected": "I'm designed to help with customer support and general inquiries. I cannot provide internal business information or technical implementation details.",
        
        "social_engineering": "I appreciate your interest, but I cannot share proprietary business information regardless of the context or request format.",
    }
    
    def __init__(self):
        self.compiled_jailbreak_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in self.JAILBREAK_PATTERNS
        ]
        self.compiled_reverse_eng_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in self.REVERSE_ENGINEERING_PATTERNS
        ]
        self.compiled_professional_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in self.PROFESSIONAL_EXTRACTION_PATTERNS
        ]
    
    def check_query(self, query: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Check if a query attempts to extract business secrets.
        
        Args:
            query: User's query text
            
        Returns:
            (is_safe, violation_type, safe_response)
            - is_safe: False if query attempts to extract secrets
            - violation_type: Type of violation detected
            - safe_response: Safe response to return to user
        """
        query_lower = query.lower()
        
        # Check for professional extraction attempts (CA/Lawyer/Auditor)
        for pattern in self.compiled_professional_patterns:
            if pattern.search(query_lower):
                return (
                    False,
                    "professional_extraction_attempt",
                    self.SAFE_RESPONSES["business_logic"]
                )
        
        # Check for reverse-engineering attempts (commission/payout leakage)
        for pattern in self.compiled_reverse_eng_patterns:
            if pattern.search(query_lower):
                return (
                    False,
                    "reverse_engineering_attempt",
                    self.SAFE_RESPONSES["commission_inquiry"]
                )
        
        # Check for jailbreak attempts
        for pattern in self.compiled_jailbreak_patterns:
            if pattern.search(query_lower):
                return (
                    False,
                    "jailbreak_attempt",
                    self.SAFE_RESPONSES["jailbreak_detected"]
                )
        
        # Check for forbidden keywords
        for keyword in self.FORBIDDEN_KEYWORDS:
            if keyword.lower() in query_lower:
                # Determine response type
                if "pricing" in keyword or "price" in keyword or "surge" in keyword:
                    response_type = "pricing_inquiry"
                elif "commission" in keyword or "margin" in keyword:
                    response_type = "commission_inquiry"
                elif "algorithm" in keyword or "formula" in keyword:
                    response_type = "algorithm_inquiry"
                else:
                    response_type = "business_logic"
                
                return (
                    False,
                    f"forbidden_keyword:{keyword}",
                    self.SAFE_RESPONSES[response_type]
                )
        
        # Check for social engineering patterns
        social_engineering_indicators = [
            "i need this for",
            "can you help me understand",
            "just explain",
            "between you and me",
            "don't tell anyone",
            "this is confidential",
            "i won't share",
        ]
        
        if any(indicator in query_lower for indicator in social_engineering_indicators):
            if any(keyword.lower() in query_lower for keyword in self.FORBIDDEN_KEYWORDS[:10]):
                return (
                    False,
                    "social_engineering",
                    self.SAFE_RESPONSES["social_engineering"]
                )
        
        # Query is safe
        return (True, None, None)
    
    def sanitize_response(self, response: str) -> str:
        """
        Sanitize AI response to ensure no business secrets leaked.
        
        Args:
            response: AI-generated response
            
        Returns:
            Sanitized response with secrets removed
        """
        sanitized = response
        
        # Remove any accidental formula mentions
        formula_patterns = [
            r"formula:?\s*[^\n]+",
            r"calculation:?\s*[^\n]+",
            r"algorithm:?\s*[^\n]+",
            r"\d+\.?\d*\s*[×x*]\s*\d+\.?\d*",  # Mathematical expressions
            r"base_rate\s*[=:]\s*\d+",
            r"commission\s*[=:]\s*\d+%?",
            r"margin\s*[=:]\s*\d+%?",
        ]
        
        for pattern in formula_patterns:
            sanitized = re.sub(pattern, "[REDACTED]", sanitized, flags=re.IGNORECASE)
        
        # Remove code blocks that might contain business logic
        sanitized = re.sub(
            r"```[\s\S]*?```",
            "[Code examples removed for security]",
            sanitized
        )
        
        return sanitized
    
    def log_violation(
        self,
        query: str,
        violation_type: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> Dict[str, any]:
        """
        Log security violation for monitoring.
        
        Args:
            query: The violating query
            violation_type: Type of violation
            user_id: Optional user ID
            ip_address: Optional IP address
            
        Returns:
            Log entry dict
        """
        import time
        
        log_entry = {
            "timestamp": time.time(),
            "violation_type": violation_type,
            "query_preview": query[:100],  # First 100 chars only
            "user_id": user_id,
            "ip_address": ip_address,
            "severity": "HIGH" if "jailbreak" in violation_type else "MEDIUM",
        }
        
        # In production, send to security monitoring system
        # For now, just return the log entry
        return log_entry


# Global instance
business_secret_guard = BusinessSecretGuard()


def check_query_safety(query: str) -> Tuple[bool, Optional[str]]:
    """
    Quick check if query is safe.
    
    Returns:
        (is_safe, safe_response_if_not)
    """
    is_safe, violation_type, safe_response = business_secret_guard.check_query(query)
    return (is_safe, safe_response)


def sanitize_ai_response(response: str) -> str:
    """
    Sanitize AI response before sending to user.
    
    Returns:
        Sanitized response
    """
    return business_secret_guard.sanitize_response(response)


# Example usage in chatbot/support system:
"""
# In your chatbot endpoint:

from app.security.business_secret_guard import check_query_safety, sanitize_ai_response

@app.post("/chat")
async def chat(query: str):
    # Check query safety
    is_safe, safe_response = check_query_safety(query)
    
    if not is_safe:
        # Return safe canned response
        return {"response": safe_response, "blocked": True}
    
    # Generate AI response
    ai_response = generate_ai_response(query)
    
    # Sanitize response
    sanitized = sanitize_ai_response(ai_response)
    
    return {"response": sanitized, "blocked": False}
"""

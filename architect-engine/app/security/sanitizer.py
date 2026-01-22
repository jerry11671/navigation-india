from __future__ import annotations

import re
from decimal import Decimal
from typing import Any, Dict, List, Optional


class DataSanitizer:
    """
    Data Sanitization Layer - Prevents AI Data Leaks
    
    Critical: Never expose internal business logic to external APIs.
    
    Sanitizes:
    - Financial metrics (exact revenue, profit, margins)
    - Pricing algorithms and formulas
    - Competitive strategies
    - Internal decision-making logic
    - Sensitive business data
    """

    @staticmethod
    def sanitize_for_external_llm(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize data before sending to external LLM APIs.
        
        Removes:
        - Exact financial figures
        - Pricing formulas
        - Competitor strategies
        - Internal metrics
        
        Keeps:
        - General context
        - Qualitative descriptions
        - Non-sensitive metadata
        """
        sanitized = {}
        
        # Redact financial data
        for key, value in data.items():
            if key in ["revenue", "profit", "margin", "cost", "price", "earnings"]:
                # Replace exact values with ranges
                sanitized[key] = DataSanitizer._anonymize_financial(value)
            
            elif key in ["roi", "profit_margin", "commission_percentage"]:
                # Replace exact percentages with qualitative
                sanitized[key] = DataSanitizer._anonymize_percentage(value)
            
            elif key in ["competitor_strategy", "pricing_algorithm", "business_logic"]:
                # Completely redact strategic data
                sanitized[key] = "[REDACTED]"
            
            elif isinstance(value, dict):
                # Recursively sanitize nested dicts
                sanitized[key] = DataSanitizer.sanitize_for_external_llm(value)
            
            elif isinstance(value, list):
                # Sanitize lists
                sanitized[key] = [
                    DataSanitizer.sanitize_for_external_llm(item) if isinstance(item, dict) else item
                    for item in value
                ]
            
            else:
                # Keep non-sensitive data
                sanitized[key] = value
        
        return sanitized

    @staticmethod
    def _anonymize_financial(value: Any) -> str:
        """
        Convert exact financial values to ranges.
        
        Example: 523,456 → "500k-600k range"
        """
        try:
            amount = float(value)
            
            if amount < 1000:
                return "< 1k"
            elif amount < 10000:
                return "1k-10k range"
            elif amount < 100000:
                return "10k-100k range"
            elif amount < 1000000:
                return "100k-1M range"
            else:
                return "> 1M"
        except Exception:
            return "[REDACTED]"

    @staticmethod
    def _anonymize_percentage(value: Any) -> str:
        """
        Convert exact percentages to qualitative descriptions.
        
        Example: 12.5% → "moderate"
        """
        try:
            pct = float(value)
            
            if pct < 5:
                return "low"
            elif pct < 15:
                return "moderate"
            elif pct < 30:
                return "high"
            else:
                return "very high"
        except Exception:
            return "[REDACTED]"

    @staticmethod
    def sanitize_logs(log_message: str) -> str:
        """
        Sanitize log messages to prevent data leaks.
        
        Redacts:
        - Exact numbers (revenue, profit, etc.)
        - API keys and tokens
        - User IDs and personal data
        - Internal strategies
        """
        sanitized = log_message
        
        # Redact numbers that look like currency
        sanitized = re.sub(r'₹[\d,]+\.?\d*', '₹[REDACTED]', sanitized)
        sanitized = re.sub(r'\$[\d,]+\.?\d*', '$[REDACTED]', sanitized)
        
        # Redact percentages
        sanitized = re.sub(r'\d+\.?\d*%', '[REDACTED]%', sanitized)
        
        # Redact API keys
        sanitized = re.sub(r'(api[_-]?key|token|secret)["\s:=]+[A-Za-z0-9_-]+', r'\1=[REDACTED]', sanitized, flags=re.IGNORECASE)
        
        # Redact user IDs
        sanitized = re.sub(r'(user[_-]?id|rider[_-]?id|driver[_-]?id)["\s:=]+[A-Za-z0-9_-]+', r'\1=[REDACTED]', sanitized, flags=re.IGNORECASE)
        
        return sanitized

    @staticmethod
    def sanitize_api_response(response: Dict[str, Any], *, for_external: bool = False) -> Dict[str, Any]:
        """
        Sanitize API responses based on audience.
        
        Args:
            response: Original response
            for_external: True if response goes to external systems
        
        Returns:
            Sanitized response
        """
        if not for_external:
            # Internal use - no sanitization needed
            return response
        
        # External use - heavy sanitization
        sanitized = {}
        
        # Whitelist of safe fields
        safe_fields = ["ok", "status", "message", "timestamp", "admin_id"]
        
        for key, value in response.items():
            if key in safe_fields:
                sanitized[key] = value
            elif isinstance(value, dict):
                sanitized[key] = DataSanitizer.sanitize_api_response(value, for_external=True)
            else:
                # Redact everything else
                sanitized[key] = "[REDACTED]"
        
        return sanitized

    @staticmethod
    def validate_no_sensitive_data(data: Dict[str, Any]) -> List[str]:
        """
        Validate that data doesn't contain sensitive information.
        
        Returns list of violations found.
        """
        violations = []
        
        # Check for exact financial figures
        for key, value in data.items():
            if isinstance(value, (int, float, Decimal)):
                if key in ["revenue", "profit", "margin", "cost"]:
                    violations.append(f"Exact financial figure exposed: {key}={value}")
            
            elif isinstance(value, str):
                # Check for patterns that look like secrets
                if re.search(r'sk_live_|sk_test_|api[_-]?key', value, re.IGNORECASE):
                    violations.append(f"Potential secret in field: {key}")
                
                # Check for exact currency amounts
                if re.search(r'₹[\d,]+\.?\d*|\$[\d,]+\.?\d*', value):
                    violations.append(f"Exact currency amount in field: {key}")
            
            elif isinstance(value, dict):
                # Recursively check nested dicts
                nested_violations = DataSanitizer.validate_no_sensitive_data(value)
                violations.extend(nested_violations)
        
        return violations

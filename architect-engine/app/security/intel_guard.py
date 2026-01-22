from __future__ import annotations

import hashlib
import random
import time
from typing import Any, Dict, Optional

from app.core.config import AppConfig


class IntelligenceGuard:
    """
    Competitive Intelligence Protection
    
    Prevents competitors and analysts from:
    - Reverse-engineering our business logic
    - Predicting our behavior
    - Fingerprinting our systems
    - Exploiting predictable patterns
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()

    @staticmethod
    def add_jitter(base_seconds: float, jitter_percent: float = 0.3) -> float:
        """
        Add random jitter to timing to prevent pattern detection.
        
        Args:
            base_seconds: Base time in seconds
            jitter_percent: Jitter as percentage of base (default: 30%)
        
        Returns:
            Time with random jitter added
        
        Example:
            base=10s, jitter=30% → returns 7-13s randomly
        """
        jitter_amount = base_seconds * jitter_percent
        return base_seconds + random.uniform(-jitter_amount, jitter_amount)

    @staticmethod
    def randomize_retry_interval(attempt: int, base_seconds: float = 2.0) -> float:
        """
        Randomize retry intervals to prevent fingerprinting.
        
        Instead of predictable exponential backoff (1s, 2s, 4s),
        use randomized intervals.
        """
        # Base exponential backoff
        exponential = base_seconds * (2 ** attempt)
        
        # Add 20-50% random jitter
        jitter_percent = random.uniform(0.2, 0.5)
        jitter = exponential * jitter_percent * random.choice([-1, 1])
        
        return max(1.0, exponential + jitter)

    @staticmethod
    def obfuscate_response(response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Obfuscate API responses to prevent business logic leaks.
        
        Techniques:
        - Add noise to numeric values
        - Round to nearest significant digit
        - Use ranges instead of exact values
        """
        obfuscated = {}
        
        for key, value in response.items():
            if isinstance(value, (int, float)):
                # Add ±5% noise to numeric values
                noise = value * random.uniform(-0.05, 0.05)
                obfuscated[key] = value + noise
            
            elif isinstance(value, dict):
                obfuscated[key] = IntelligenceGuard.obfuscate_response(value)
            
            else:
                obfuscated[key] = value
        
        return obfuscated

    @staticmethod
    def generate_decoy_traffic():
        """
        Generate decoy API calls to mask real patterns.
        
        Prevents analysts from identifying our actual scraping/monitoring patterns.
        """
        # Placeholder: In production, make random API calls to competitors
        # to mask our real monitoring patterns
        pass

    @staticmethod
    def encrypt_strategic_data(data: str, *, key: Optional[str] = None) -> str:
        """
        Encrypt strategic data at rest.
        
        Prevents competitors from reading our stored strategies if they gain access.
        """
        if key is None:
            # Use a derived key (in production, use proper key management)
            key = hashlib.sha256(b"navigate_strategic_key").hexdigest()
        
        # Placeholder: In production, use proper encryption (AES-256)
        # For now, just hash to demonstrate the concept
        encrypted = hashlib.sha256(f"{data}{key}".encode()).hexdigest()
        
        return encrypted

    @staticmethod
    def validate_request_origin(request_headers: Dict[str, str]) -> bool:
        """
        Validate that API requests come from authorized sources.
        
        Prevents competitors from querying our APIs.
        """
        # Check for required headers
        if "X-Architect-Key" not in request_headers:
            return False
        
        if "X-Architect-Admin-Id" not in request_headers:
            return False
        
        # In production, validate against whitelist of IPs/domains
        
        return True

    @staticmethod
    def rate_limit_key(identifier: str) -> str:
        """
        Generate rate limit key for request throttling.
        
        Prevents abuse and competitive intelligence gathering.
        """
        return f"rate_limit:{identifier}:{int(time.time() / 60)}"  # Per-minute buckets

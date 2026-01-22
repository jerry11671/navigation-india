from __future__ import annotations

import random
import time
from typing import Dict, List


class AntiFingerprintingService:
    """
    Anti-Fingerprinting Service
    
    Prevents competitors and analysts from:
    - Predicting our behavior patterns
    - Identifying our scraping schedules
    - Fingerprinting our infrastructure
    - Reverse-engineering our algorithms
    """

    # Randomized user agents to prevent fingerprinting
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X) AppleWebKit/605.1.15",
        "Mozilla/5.0 (iPad; CPU OS 14_7_1 like Mac OS X) AppleWebKit/605.1.15",
    ]

    @staticmethod
    def get_random_user_agent() -> str:
        """
        Get random user agent to prevent fingerprinting.
        """
        return random.choice(AntiFingerprintingService.USER_AGENTS)

    @staticmethod
    def randomize_scraping_interval(base_hours: int = 6) -> float:
        """
        Randomize scraping intervals to prevent pattern detection.
        
        Instead of scraping every 6 hours exactly,
        randomize between 4-8 hours.
        """
        min_hours = base_hours * 0.7
        max_hours = base_hours * 1.3
        
        return random.uniform(min_hours, max_hours) * 3600  # Convert to seconds

    @staticmethod
    def add_request_jitter(base_delay_seconds: float = 1.0) -> float:
        """
        Add random jitter to request timing.
        
        Prevents predictable request patterns.
        """
        jitter = random.uniform(0.5, 1.5)
        return base_delay_seconds * jitter

    @staticmethod
    def randomize_retry_backoff(attempt: int, base_seconds: float = 2.0) -> float:
        """
        Randomize retry backoff to prevent fingerprinting.
        
        Instead of predictable 1s, 2s, 4s,
        use randomized intervals with jitter.
        """
        # Exponential base
        exponential = base_seconds * (2 ** attempt)
        
        # Add 20-50% random jitter
        jitter_percent = random.uniform(0.2, 0.5)
        jitter = exponential * jitter_percent * random.choice([-1, 1])
        
        return max(1.0, exponential + jitter)

    @staticmethod
    def obfuscate_timing_patterns() -> Dict[str, float]:
        """
        Generate randomized timing patterns for operations.
        
        Returns:
            Dictionary of randomized intervals for various operations
        """
        return {
            "scraping_interval_seconds": AntiFingerprintingService.randomize_scraping_interval(6),
            "health_check_interval_seconds": random.uniform(20, 40),
            "report_generation_interval_seconds": random.uniform(3500, 3700),  # ~1 hour ± variance
            "competitor_scan_interval_seconds": random.uniform(18000, 25200),  # ~6 hours ± variance
        }

    @staticmethod
    def generate_decoy_requests(target_urls: List[str], count: int = 5) -> None:
        """
        Generate decoy requests to mask real patterns.
        
        Makes random requests to competitor sites to hide our actual monitoring.
        """
        # Placeholder: In production, make actual decoy requests
        # to mask our real competitive intelligence gathering
        pass

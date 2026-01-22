"""
Adaptive Rate Limiter for External API Calls
Quantum-inspired adaptive throttling
"""

import asyncio
import time
from collections import deque
from typing import Optional


class AdaptiveRateLimiter:
    """
    Adaptive rate limiter with quantum-inspired throttling
    
    Theory: Token bucket algorithm with adaptive refill rate
    - Starts conservative (10 calls/hour)
    - Increases rate if no errors (up to 100 calls/hour)
    - Decreases rate on errors (down to 1 call/hour)
    - Quantum aspect: Refill rate exists in superposition, collapses based on success
    """

    def __init__(
        self,
        initial_rate: int = 10,  # calls per hour
        min_rate: int = 1,
        max_rate: int = 100,
    ):
        self.current_rate = initial_rate
        self.min_rate = min_rate
        self.max_rate = max_rate
        
        self.tokens = initial_rate
        self.last_refill = time.time()
        self.call_history: deque = deque(maxlen=1000)

    async def acquire(self, api_name: str) -> bool:
        """
        Acquire token to make API call
        
        Returns: True if allowed, False if rate limited
        """
        # Refill tokens
        await self._refill_tokens()
        
        if self.tokens >= 1:
            self.tokens -= 1
            self.call_history.append({
                "api": api_name,
                "timestamp": time.time(),
                "allowed": True,
            })
            return True
        else:
            print(f"⏱️ RateLimiter: Rate limit reached for {api_name} ({self.current_rate} calls/hour)")
            self.call_history.append({
                "api": api_name,
                "timestamp": time.time(),
                "allowed": False,
            })
            return False

    async def _refill_tokens(self):
        """Refill tokens based on adaptive rate"""
        now = time.time()
        elapsed = now - self.last_refill
        
        # Refill rate (tokens per second)
        refill_rate = self.current_rate / 3600
        
        # Add tokens
        tokens_to_add = elapsed * refill_rate
        self.tokens = min(self.current_rate, self.tokens + tokens_to_add)
        
        self.last_refill = now

    async def record_success(self, api_name: str):
        """Record successful API call - increase rate"""
        # Adaptive increase (quantum collapse to higher rate)
        self.current_rate = min(self.max_rate, self.current_rate * 1.1)
        print(f"📈 RateLimiter: Increased rate to {self.current_rate:.0f} calls/hour")

    async def record_failure(self, api_name: str):
        """Record failed API call - decrease rate"""
        # Adaptive decrease (quantum collapse to lower rate)
        self.current_rate = max(self.min_rate, self.current_rate * 0.5)
        print(f"📉 RateLimiter: Decreased rate to {self.current_rate:.0f} calls/hour")

    def get_stats(self) -> dict:
        """Get rate limiter statistics"""
        recent_calls = [c for c in self.call_history if time.time() - c["timestamp"] < 3600]
        allowed = len([c for c in recent_calls if c["allowed"]])
        rejected = len([c for c in recent_calls if not c["allowed"]])
        
        return {
            "current_rate": self.current_rate,
            "tokens_available": self.tokens,
            "calls_last_hour": len(recent_calls),
            "allowed": allowed,
            "rejected": rejected,
        }

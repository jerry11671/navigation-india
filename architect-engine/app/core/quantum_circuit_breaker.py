"""
Quantum-Inspired Circuit Breaker for External APIs
Adaptive recovery with multi-state transitions
"""

import asyncio
import time
from collections import deque
from enum import Enum
from typing import Any, Callable, Optional


class CircuitState(str, Enum):
    CLOSED = "CLOSED"  # Normal operation
    OPEN = "OPEN"  # Too many failures, reject requests
    HALF_OPEN = "HALF_OPEN"  # Testing recovery
    ADAPTIVE = "ADAPTIVE"  # Quantum-inspired: Gradual recovery


class QuantumCircuitBreaker:
    """
    Advanced circuit breaker with quantum-inspired adaptive recovery
    
    Theory: Multi-state circuit with probabilistic transitions
    - CLOSED → OPEN (after threshold failures)
    - OPEN → HALF_OPEN (after timeout)
    - HALF_OPEN → ADAPTIVE (partial success)
    - ADAPTIVE → CLOSED (full recovery)
    
    Quantum aspect: Success probability gradually increases in ADAPTIVE state
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout_seconds: int = 60,
        half_open_max_calls: int = 3,
    ):
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.half_open_max_calls = half_open_max_calls
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = 0
        self.failure_history: deque = deque(maxlen=100)
        self.adaptive_success_rate = 0.0

    async def call(self, operation: Callable, fallback: Optional[Callable] = None) -> Any:
        """
        Execute operation with circuit breaker protection
        
        Returns: Result or fallback value
        """
        # Check circuit state
        if self.state == CircuitState.OPEN:
            # Check if timeout elapsed
            if time.time() - self.last_failure_time > self.timeout_seconds:
                print("🔄 CircuitBreaker: Transitioning OPEN → HALF_OPEN")
                self.state = CircuitState.HALF_OPEN
                self.success_count = 0
            else:
                print("⛔ CircuitBreaker: Circuit OPEN, using fallback")
                return await fallback() if fallback else None
        
        # Execute operation
        try:
            result = await operation()
            
            # Success
            await self._record_success()
            return result
            
        except Exception as e:
            # Failure
            await self._record_failure(e)
            
            print(f"❌ CircuitBreaker: Operation failed: {e}")
            return await fallback() if fallback else None

    async def _record_success(self):
        """Record successful operation"""
        self.success_count += 1
        
        if self.state == CircuitState.HALF_OPEN:
            if self.success_count >= self.half_open_max_calls:
                # Transition to ADAPTIVE state (gradual recovery)
                print("✅ CircuitBreaker: Transitioning HALF_OPEN → ADAPTIVE")
                self.state = CircuitState.ADAPTIVE
                self.adaptive_success_rate = 0.5  # Start at 50%
        
        elif self.state == CircuitState.ADAPTIVE:
            # Increase success rate
            self.adaptive_success_rate = min(1.0, self.adaptive_success_rate + 0.1)
            
            if self.adaptive_success_rate >= 0.95:
                # Full recovery
                print("✅ CircuitBreaker: Transitioning ADAPTIVE → CLOSED (full recovery)")
                self.state = CircuitState.CLOSED
                self.failure_count = 0

    async def _record_failure(self, exception: Exception):
        """Record failed operation"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        self.failure_history.append({
            "timestamp": time.time(),
            "exception": str(exception),
            "state": self.state,
        })
        
        if self.state == CircuitState.CLOSED:
            if self.failure_count >= self.failure_threshold:
                print(f"🚨 CircuitBreaker: Transitioning CLOSED → OPEN (threshold reached)")
                self.state = CircuitState.OPEN
        
        elif self.state == CircuitState.HALF_OPEN:
            # Failed during testing, back to OPEN
            print("⚠️ CircuitBreaker: Transitioning HALF_OPEN → OPEN (test failed)")
            self.state = CircuitState.OPEN
        
        elif self.state == CircuitState.ADAPTIVE:
            # Decrease success rate
            self.adaptive_success_rate = max(0.0, self.adaptive_success_rate - 0.2)
            
            if self.adaptive_success_rate < 0.3:
                # Too many failures, back to OPEN
                print("⚠️ CircuitBreaker: Transitioning ADAPTIVE → OPEN (recovery failed)")
                self.state = CircuitState.OPEN

    def get_state(self) -> dict:
        """Get circuit breaker state"""
        return {
            "state": self.state,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "adaptive_success_rate": self.adaptive_success_rate,
            "recent_failures": list(self.failure_history)[-5:],
        }

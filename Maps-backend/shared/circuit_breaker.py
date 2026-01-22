"""
Circuit Breaker Pattern for BAU (Business As Usual) Safety.

Implements circuit breaker to detect dependency failures and enter DEGRADED mode.
"""

import asyncio
import time
from enum import Enum
from typing import Optional, Callable, Any, Dict, List
from dataclasses import dataclass, field
from threading import Lock


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "CLOSED"  # Normal operation
    OPEN = "OPEN"  # Failing, reject requests immediately
    HALF_OPEN = "HALF_OPEN"  # Testing if dependency recovered


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker."""
    failure_threshold: int = 5  # Open circuit after N failures
    success_threshold: int = 2  # Close circuit after N successes in half-open
    timeout: float = 60.0  # Time to wait before trying half-open (seconds)
    window_seconds: float = 10.0  # Failure counting window (seconds)
    expected_exception: tuple = (Exception,)  # Exceptions that count as failures


@dataclass
class CircuitBreakerStats:
    """Statistics for circuit breaker."""
    failures: int = 0
    successes: int = 0
    last_failure_time: Optional[float] = None
    state: CircuitState = CircuitState.CLOSED
    total_requests: int = 0
    total_failures: int = 0
    total_successes: int = 0
    recent_failure_times: List[float] = field(default_factory=list)


class CircuitBreaker:
    """
    Circuit breaker implementation for dependency health monitoring.
    
    Prevents cascading failures by stopping requests when dependency is down.
    """
    
    def __init__(
        self,
        name: str,
        config: Optional[CircuitBreakerConfig] = None,
        logger: Optional[Any] = None
    ):
        """
        Initialize circuit breaker.
        
        Args:
            name: Name of the circuit breaker (e.g., "redis", "razorpay")
            config: Circuit breaker configuration
            logger: Logger instance
        """
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.logger = logger
        self.stats = CircuitBreakerStats()
        self._lock = Lock()
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function with circuit breaker protection.
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            CircuitBreakerOpenError: If circuit is open
            Exception: Original exception from function
        """
        with self._lock:
            self.stats.total_requests += 1
            
            # Check circuit state
            if self.stats.state == CircuitState.OPEN:
                # Check if timeout has passed
                if self.stats.last_failure_time:
                    elapsed = time.time() - self.stats.last_failure_time
                    if elapsed >= self.config.timeout:
                        self.stats.state = CircuitState.HALF_OPEN
                        self.stats.failures = 0
                        self.stats.successes = 0
                        if self.logger:
                            self.logger.info(
                                f"Circuit breaker {self.name} entering HALF_OPEN state"
                            )
                    else:
                        raise CircuitBreakerOpenError(
                            f"Circuit breaker {self.name} is OPEN. "
                            f"Retry after {self.config.timeout - elapsed:.1f} seconds"
                        )
            
            # Execute function
            try:
                result = func(*args, **kwargs)
                self._on_success()
                return result
            except self.config.expected_exception as e:
                self._on_failure()
                raise
    
    async def call_async(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute async function with circuit breaker protection.
        
        Args:
            func: Async function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            CircuitBreakerOpenError: If circuit is open
            Exception: Original exception from function
        """
        with self._lock:
            self.stats.total_requests += 1
            
            # Check circuit state
            if self.stats.state == CircuitState.OPEN:
                # Check if timeout has passed
                if self.stats.last_failure_time:
                    elapsed = time.time() - self.stats.last_failure_time
                    if elapsed >= self.config.timeout:
                        self.stats.state = CircuitState.HALF_OPEN
                        self.stats.failures = 0
                        self.stats.successes = 0
                        if self.logger:
                            self.logger.info(
                                f"Circuit breaker {self.name} entering HALF_OPEN state"
                            )
                    else:
                        raise CircuitBreakerOpenError(
                            f"Circuit breaker {self.name} is OPEN. "
                            f"Retry after {self.config.timeout - elapsed:.1f} seconds"
                        )
            
            # Execute function
            try:
                result = await func(*args, **kwargs)
                self._on_success()
                return result
            except self.config.expected_exception as e:
                self._on_failure()
                raise
    
    def _on_success(self):
        """Handle successful execution."""
        with self._lock:
            self.stats.total_successes += 1
            
            if self.stats.state == CircuitState.HALF_OPEN:
                self.stats.successes += 1
                if self.stats.successes >= self.config.success_threshold:
                    self.stats.state = CircuitState.CLOSED
                    self.stats.failures = 0
                    self.stats.successes = 0
                    if self.logger:
                        self.logger.info(
                            f"Circuit breaker {self.name} recovered to CLOSED state"
                        )
            elif self.stats.state == CircuitState.CLOSED:
                # Reset failure count on success
                self.stats.failures = 0


    def record_success(self) -> None:
        self._on_success()
    
    def _on_failure(self):
        """Handle failed execution."""
        with self._lock:
            self.stats.total_failures += 1
            self.stats.failures += 1
            self.stats.last_failure_time = time.time()

            now = time.time()
            self.stats.recent_failure_times.append(now)
            window_start = now - float(self.config.window_seconds)
            self.stats.recent_failure_times = [
                t for t in self.stats.recent_failure_times if t >= window_start
            ]
            window_failures = len(self.stats.recent_failure_times)
            
            if self.stats.state == CircuitState.HALF_OPEN:
                # Failed during test, go back to OPEN
                self.stats.state = CircuitState.OPEN
                self.stats.successes = 0
                if self.logger:
                    self.logger.warning(
                        f"Circuit breaker {self.name} failed during HALF_OPEN, "
                        f"returning to OPEN state"
                    )
            elif self.stats.state == CircuitState.CLOSED:
                # Check if we should open circuit
                if window_failures >= self.config.failure_threshold:
                    self.stats.state = CircuitState.OPEN
                    if self.logger:
                        self.logger.critical(
                            f"Circuit breaker {self.name} opened after "
                            f"{window_failures} failures. Entering DEGRADED mode."
                        )


    def record_failure(self) -> None:
        self._on_failure()
    
    def is_open(self) -> bool:
        """Check if circuit is open."""
        return self.stats.state == CircuitState.OPEN
    
    def is_degraded(self) -> bool:
        """Check if circuit is in degraded mode (OPEN or HALF_OPEN)."""
        return self.stats.state in (CircuitState.OPEN, CircuitState.HALF_OPEN)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        with self._lock:
            now = time.time()
            window_start = now - float(self.config.window_seconds)
            window_failures = len([t for t in self.stats.recent_failure_times if t >= window_start])
            return {
                "name": self.name,
                "state": self.stats.state.value,
                "failures": self.stats.failures,
                "window_failures": window_failures,
                "window_seconds": float(self.config.window_seconds),
                "successes": self.stats.successes,
                "total_requests": self.stats.total_requests,
                "total_failures": self.stats.total_failures,
                "total_successes": self.stats.total_successes,
                "last_failure_time": self.stats.last_failure_time,
                "is_degraded": self.is_degraded()
            }
    
    def reset(self):
        """Manually reset circuit breaker to CLOSED state."""
        with self._lock:
            self.stats.state = CircuitState.CLOSED
            self.stats.failures = 0
            self.stats.successes = 0
            self.stats.last_failure_time = None
            self.stats.recent_failure_times = []
            if self.logger:
                self.logger.info(f"Circuit breaker {self.name} manually reset")


class CircuitBreakerOpenError(Exception):
    """Exception raised when circuit breaker is open."""
    pass


# Global circuit breakers registry
_circuit_breakers: Dict[str, CircuitBreaker] = {}


def get_circuit_breaker(name: str, logger: Optional[Any] = None) -> CircuitBreaker:
    """
    Get or create a circuit breaker instance.
    
    Args:
        name: Circuit breaker name
        logger: Logger instance
        
    Returns:
        Circuit breaker instance
    """
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(name, logger=logger)
    return _circuit_breakers[name]


def get_circuit_breaker_with_config(
    name: str,
    config: CircuitBreakerConfig,
    logger: Optional[Any] = None,
) -> CircuitBreaker:
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(name, config=config, logger=logger)
    return _circuit_breakers[name]


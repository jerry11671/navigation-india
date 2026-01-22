"""
Centralized Resilience - Unified @retry decorator for transient failures.

Each agent instance manages its own retry state to prevent cascading failures.
"""

import asyncio
import functools
import time
from typing import Callable, Optional, Type, Tuple, Any
from datetime import datetime, timedelta


class RetryError(Exception):
    pass


async def retry_async(
    func: Callable[[], Any],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
) -> Any:
    attempt = 0
    delay = base_delay
    last_exc: Optional[BaseException] = None
    while attempt < max_retries:
        try:
            return await func()
        except exceptions as e:
            last_exc = e
            attempt += 1
            if attempt >= max_retries:
                break
            await asyncio.sleep(delay)
            delay = min(max_delay, delay * 2)
    raise RetryError(str(last_exc) if last_exc else "retry_async failed")


class RetryState:
    """Retry state for a single agent instance."""
    
    def __init__(self):
        """Initialize retry state."""
        from typing import Dict
        self.retry_counts: Dict[str, int] = {}
        self.last_retry_time: Dict[str, datetime] = {}
        self.circuit_breaker_state: Dict[str, bool] = {}  # True = open (failing)
    
    def reset(self, key: str):
        """Reset retry state for a key."""
        self.retry_counts.pop(key, None)
        self.last_retry_time.pop(key, None)
        self.circuit_breaker_state.pop(key, None)


# Global retry state (one per process)
_retry_state = RetryState()


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    circuit_breaker_threshold: int = 5,
    circuit_breaker_timeout: int = 60
):
    """
    Retry decorator for handling transient failures.
    
    Each agent instance manages its own retry state to prevent cascading failures.
    
    Args:
        max_attempts: Maximum number of retry attempts
        delay: Initial delay between retries (seconds)
        backoff: Backoff multiplier
        exceptions: Tuple of exceptions to catch and retry
        circuit_breaker_threshold: Number of consecutive failures before opening circuit
        circuit_breaker_timeout: Seconds before attempting to close circuit breaker
        
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        func_key = f"{func.__module__}.{func.__name__}"
        
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                """Async retry wrapper."""
                attempt = 0
                current_delay = delay
                
                # Check circuit breaker
                if _retry_state.circuit_breaker_state.get(func_key, False):
                    last_failure = _retry_state.last_retry_time.get(func_key)
                    if last_failure:
                        time_since_failure = (datetime.utcnow() - last_failure).total_seconds()
                        if time_since_failure < circuit_breaker_timeout:
                            raise Exception(
                                f"Circuit breaker open for {func_key}. "
                                f"Last failure: {time_since_failure:.1f}s ago"
                            )
                    else:
                        # Reset circuit breaker if timeout passed
                        _retry_state.circuit_breaker_state[func_key] = False
                        _retry_state.retry_counts[func_key] = 0
                
                while attempt < max_attempts:
                    try:
                        result = await func(*args, **kwargs)
                        # Success - reset retry state
                        _retry_state.retry_counts[func_key] = 0
                        _retry_state.circuit_breaker_state[func_key] = False
                        return result
                    except exceptions as e:
                        attempt += 1
                        _retry_state.retry_counts[func_key] = attempt
                        _retry_state.last_retry_time[func_key] = datetime.utcnow()
                        
                        if attempt >= max_attempts:
                            # Open circuit breaker if threshold reached
                            if attempt >= circuit_breaker_threshold:
                                _retry_state.circuit_breaker_state[func_key] = True
                            raise
                        
                        # Wait before retry
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff
                
                raise Exception(f"Max retry attempts ({max_attempts}) exceeded for {func_key}")
            
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs) -> Any:
                """Sync retry wrapper."""
                attempt = 0
                current_delay = delay
                
                # Check circuit breaker
                if _retry_state.circuit_breaker_state.get(func_key, False):
                    last_failure = _retry_state.last_retry_time.get(func_key)
                    if last_failure:
                        time_since_failure = (datetime.utcnow() - last_failure).total_seconds()
                        if time_since_failure < circuit_breaker_timeout:
                            raise Exception(
                                f"Circuit breaker open for {func_key}. "
                                f"Last failure: {time_since_failure:.1f}s ago"
                            )
                    else:
                        _retry_state.circuit_breaker_state[func_key] = False
                        _retry_state.retry_counts[func_key] = 0
                
                while attempt < max_attempts:
                    try:
                        result = func(*args, **kwargs)
                        # Success - reset retry state
                        _retry_state.retry_counts[func_key] = 0
                        _retry_state.circuit_breaker_state[func_key] = False
                        return result
                    except exceptions as e:
                        attempt += 1
                        _retry_state.retry_counts[func_key] = attempt
                        _retry_state.last_retry_time[func_key] = datetime.utcnow()
                        
                        if attempt >= max_attempts:
                            if attempt >= circuit_breaker_threshold:
                                _retry_state.circuit_breaker_state[func_key] = True
                            raise
                        
                        # Wait before retry
                        time.sleep(current_delay)
                        current_delay *= backoff
                
                raise Exception(f"Max retry attempts ({max_attempts}) exceeded for {func_key}")
            
            return sync_wrapper
    
    return decorator

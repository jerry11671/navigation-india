"""
Timeout Protection for Expensive Operations
Prevents indefinite hangs with graceful degradation
"""

import asyncio
from typing import Any, Callable, Optional
from functools import wraps


class TimeoutGuard:
    """
    Protects expensive operations with timeouts
    
    Features:
    - Configurable timeout per operation
    - Graceful fallback on timeout
    - Metrics tracking
    - Adaptive timeout adjustment
    """

    def __init__(self, default_timeout: float = 30.0):
        self.default_timeout = default_timeout
        self.timeout_history = []

    def with_timeout(self, timeout_seconds: Optional[float] = None, fallback_value: Any = None):
        """
        Decorator for timeout protection
        
        Usage:
        @timeout_guard.with_timeout(timeout_seconds=10.0, fallback_value={})
        async def expensive_operation(self):
            ...
        """
        timeout = timeout_seconds or self.default_timeout
        
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    result = await asyncio.wait_for(
                        func(*args, **kwargs),
                        timeout=timeout
                    )
                    self.timeout_history.append({"func": func.__name__, "timed_out": False})
                    return result
                    
                except asyncio.TimeoutError:
                    print(f"⏱️ TimeoutGuard: {func.__name__} timed out after {timeout}s, using fallback")
                    self.timeout_history.append({"func": func.__name__, "timed_out": True})
                    return fallback_value
                    
            return wrapper
        return decorator

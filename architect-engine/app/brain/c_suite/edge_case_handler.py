from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional, Callable
from functools import wraps

from app.core.config import AppConfig


class CSuiteEdgeCaseHandler:
    """
    Comprehensive edge case handling for all C-suite agents.
    
    Provides decorators and utilities for:
    - Network failure resilience
    - Data inconsistency handling
    - Redis connection failures
    - Timeout management
    - Safe fallbacks
    - Error recovery
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()

    @staticmethod
    def with_redis_fallback(fallback_value: Any = None):
        """
        Decorator for Redis operations with safe fallback.
        
        Usage:
        @with_redis_fallback(fallback_value={})
        async def get_data_from_redis(self):
            # Redis operation
        """
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    print(f"⚠️ Redis operation failed: {e}. Using fallback.")
                    return fallback_value
            return wrapper
        return decorator

    @staticmethod
    def with_retry(max_retries: int = 3, backoff_seconds: float = 1.0):
        """
        Decorator for operations with exponential backoff retry.
        
        Usage:
        @with_retry(max_retries=3, backoff_seconds=2.0)
        async def call_external_api(self):
            # API call
        """
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                last_exception = None
                
                for attempt in range(max_retries):
                    try:
                        return await func(*args, **kwargs)
                    except Exception as e:
                        last_exception = e
                        if attempt < max_retries - 1:
                            wait_time = backoff_seconds * (2 ** attempt)
                            print(f"⚠️ Attempt {attempt + 1}/{max_retries} failed: {e}. Retrying in {wait_time}s...")
                            await asyncio.sleep(wait_time)
                        else:
                            print(f"❌ All {max_retries} attempts failed: {e}")
                
                raise last_exception
            return wrapper
        return decorator

    @staticmethod
    def with_timeout(timeout_seconds: float = 30.0, fallback_value: Any = None):
        """
        Decorator for operations with timeout.
        
        Usage:
        @with_timeout(timeout_seconds=10.0, fallback_value={})
        async def slow_operation(self):
            # Potentially slow operation
        """
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    return await asyncio.wait_for(
                        func(*args, **kwargs),
                        timeout=timeout_seconds
                    )
                except asyncio.TimeoutError:
                    print(f"⚠️ Operation timed out after {timeout_seconds}s. Using fallback.")
                    return fallback_value
            return wrapper
        return decorator

    @staticmethod
    def with_safe_fallback(fallback_func: Callable):
        """
        Decorator for operations with custom fallback function.
        
        Usage:
        @with_safe_fallback(fallback_func=lambda: {"status": "unavailable"})
        async def risky_operation(self):
            # Risky operation
        """
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    print(f"⚠️ Operation failed: {e}. Using safe fallback.")
                    return fallback_func()
            return wrapper
        return decorator

    @staticmethod
    async def handle_network_failure(
        operation: Callable,
        *,
        max_retries: int = 3,
        fallback_value: Any = None,
    ) -> Any:
        """
        Handle network failures with retry and fallback.
        
        Edge cases:
        - Connection timeout
        - DNS failure
        - Network unreachable
        - SSL errors
        """
        for attempt in range(max_retries):
            try:
                return await operation()
            except (ConnectionError, TimeoutError, OSError) as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"⚠️ Network failure (attempt {attempt + 1}/{max_retries}): {e}")
                    print(f"   Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    print(f"❌ Network operation failed after {max_retries} attempts")
                    return fallback_value

    @staticmethod
    def validate_financial_calculation(value: Any) -> bool:
        """
        Validate financial calculation results.
        
        Edge cases:
        - Negative balances
        - Overflow errors
        - NaN values
        - Infinity values
        """
        try:
            from decimal import Decimal
            
            if value is None:
                return False
            
            # Convert to Decimal for validation
            decimal_value = Decimal(str(value))
            
            # Check for negative (invalid for most financial metrics)
            if decimal_value < 0:
                print(f"⚠️ Financial validation failed: Negative value {decimal_value}")
                return False
            
            # Check for unreasonably large values (potential overflow)
            if decimal_value > Decimal("1000000000000"):  # 1 trillion
                print(f"⚠️ Financial validation failed: Overflow {decimal_value}")
                return False
            
            return True
            
        except Exception as e:
            print(f"⚠️ Financial validation failed: {e}")
            return False

    @staticmethod
    def validate_data_freshness(timestamp_ms: int, max_age_hours: int = 4) -> bool:
        """
        Validate data freshness per constitutional requirement.
        
        Edge case: Stale data (> 4 hours old)
        """
        import time
        
        current_ms = int(time.time() * 1000)
        age_ms = current_ms - timestamp_ms
        age_hours = age_ms / (1000 * 3600)
        
        if age_hours > max_age_hours:
            print(f"⚠️ Data freshness validation failed: Data is {age_hours:.1f} hours old (max: {max_age_hours})")
            return False
        
        return True

    @staticmethod
    def require_minimum_samples(samples: list, minimum: int = 10) -> bool:
        """
        Validate statistical significance per constitutional requirement.
        
        Edge case: Insufficient data for reliable metrics
        """
        if len(samples) < minimum:
            print(f"⚠️ Statistical significance validation failed: Only {len(samples)} samples (minimum: {minimum})")
            return False
        
        return True

    @staticmethod
    async def with_circuit_breaker(
        operation: Callable,
        *,
        failure_threshold: int = 5,
        timeout_seconds: float = 60.0,
    ) -> Any:
        """
        Circuit breaker pattern for external service calls.
        
        Edge cases:
        - Service repeatedly failing
        - Cascading failures
        - Resource exhaustion
        """
        # Simplified circuit breaker (in production, use proper library)
        try:
            return await asyncio.wait_for(operation(), timeout=timeout_seconds)
        except asyncio.TimeoutError:
            print(f"⚠️ Circuit breaker: Operation timed out after {timeout_seconds}s")
            raise
        except Exception as e:
            print(f"⚠️ Circuit breaker: Operation failed: {e}")
            raise

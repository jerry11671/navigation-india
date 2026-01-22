"""
Global Exception Handler with VP SRE Integration

Catches all exceptions, logs with context, and reports to VP SRE for monitoring.
"""

from __future__ import annotations

import traceback
import sys
from datetime import datetime
from typing import Any, Dict, Optional
from functools import wraps

import redis


class ExceptionReporter:
    """
    Reports exceptions to VP SRE for monitoring and auto-fix.
    
    Features:
    - Structured exception logging
    - Stack trace capture
    - Context preservation
    - VP SRE notification
    - CTO escalation for critical issues
    """
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.redis = redis_client
    
    def report_exception(
        self,
        exception: Exception,
        service_name: str,
        function_name: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Report exception to VP SRE.
        
        Args:
            exception: The exception that occurred
            service_name: Name of the service
            function_name: Name of the function where exception occurred
            context: Additional context (request data, user info, etc.)
            
        Returns:
            Exception ID for tracking
        """
        exception_id = f"exc_{int(datetime.utcnow().timestamp() * 1000)}"
        
        # Capture full stack trace
        exc_type, exc_value, exc_traceback = sys.exc_info()
        stack_trace = ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        
        # Build exception report
        report = {
            "exception_id": exception_id,
            "timestamp": datetime.utcnow().isoformat(),
            "service": service_name,
            "function": function_name,
            "exception_type": type(exception).__name__,
            "exception_message": str(exception),
            "stack_trace": stack_trace,
            "context": context or {},
            "severity": self._determine_severity(exception),
        }
        
        # Log to console
        print(f"🚨 EXCEPTION: {service_name}.{function_name}")
        print(f"   Type: {report['exception_type']}")
        print(f"   Message: {report['exception_message']}")
        print(f"   Severity: {report['severity']}")
        print(f"   Exception ID: {exception_id}")
        
        # Store in Redis for VP SRE monitoring
        if self.redis:
            try:
                # Add to exceptions queue
                self.redis.lpush(
                    "vp_sre:exceptions",
                    str(report)
                )
                
                # Set expiry on queue (keep last 1000 exceptions)
                queue_len = self.redis.llen("vp_sre:exceptions")
                if queue_len > 1000:
                    self.redis.ltrim("vp_sre:exceptions", 0, 999)
                
                # If critical, alert VP SRE immediately
                if report["severity"] in ["CRITICAL", "HIGH"]:
                    self.redis.publish("vp_sre:critical_exception", str(report))
            
            except Exception as e:
                print(f"   ⚠️ Failed to report to VP SRE: {e}")
        
        return exception_id
    
    def _determine_severity(self, exception: Exception) -> str:
        """Determine exception severity."""
        exc_type = type(exception).__name__
        exc_msg = str(exception).lower()
        
        # Critical: Database, Redis, or service unavailable
        if any(x in exc_type for x in ["ConnectionError", "TimeoutError", "DatabaseError"]):
            return "CRITICAL"
        
        if any(x in exc_msg for x in ["connection refused", "cannot connect", "timeout"]):
            return "CRITICAL"
        
        # High: Authentication, authorization, data integrity
        if any(x in exc_type for x in ["AuthenticationError", "PermissionError", "IntegrityError"]):
            return "HIGH"
        
        if any(x in exc_msg for x in ["unauthorized", "forbidden", "duplicate key"]):
            return "HIGH"
        
        # Medium: Validation, not found
        if any(x in exc_type for x in ["ValidationError", "ValueError", "KeyError"]):
            return "MEDIUM"
        
        if "not found" in exc_msg or "404" in exc_msg:
            return "MEDIUM"
        
        # Low: Everything else
        return "LOW"


# Global exception reporter
_exception_reporter = ExceptionReporter()


def with_exception_handling(service_name: str):
    """
    Decorator to add exception handling to any function.
    
    Usage:
        @with_exception_handling("support-service")
        async def my_function():
            # Your code here
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                exception_id = _exception_reporter.report_exception(
                    exception=e,
                    service_name=service_name,
                    function_name=func.__name__,
                    context={"args": str(args)[:200], "kwargs": str(kwargs)[:200]},
                )
                # Re-raise exception after reporting
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                exception_id = _exception_reporter.report_exception(
                    exception=e,
                    service_name=service_name,
                    function_name=func.__name__,
                    context={"args": str(args)[:200], "kwargs": str(kwargs)[:200]},
                )
                # Re-raise exception after reporting
                raise
        
        # Return appropriate wrapper based on function type
        if hasattr(func, '__code__') and func.__code__.co_flags & 0x80:  # CO_COROUTINE
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def set_redis_client(redis_client: redis.Redis):
    """Set Redis client for exception reporting."""
    global _exception_reporter
    _exception_reporter.redis = redis_client

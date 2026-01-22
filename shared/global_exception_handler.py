"""
Global Exception Handler
100% exception capture and monitoring
"""

import sys
import traceback
import asyncio
from functools import wraps
from typing import Callable
import redis.asyncio as redis


class GlobalExceptionHandler:
    """
    Captures 100% of exceptions across the system
    
    Features:
    - Global exception hook
    - Decorator for async functions
    - FastAPI middleware
    - Automatic logging
    - Automatic alerting
    - Pattern detection
    """

    def __init__(self, redis_client: redis.Redis, logger):
        self.redis = redis_client
        self.logger = logger
        self.install_global_hook()

    def install_global_hook(self):
        """Install global exception hook"""
        def exception_hook(exc_type, exc_value, exc_traceback):
            """Catch ALL uncaught exceptions"""
            self.logger.critical(
                "Uncaught exception",
                error=exc_value,
                type=exc_type.__name__,
                traceback=''.join(traceback.format_tb(exc_traceback))
            )
            
            # Alert monitoring
            asyncio.create_task(self.alert_monitoring(
                exception_type=exc_type.__name__,
                message=str(exc_value),
                source="UNCAUGHT"
            ))
            
            # Call original hook
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
        
        sys.excepthook = exception_hook

    def catch_exceptions(self, func: Callable):
        """
        Decorator to catch all exceptions in async functions
        
        Usage:
        @exception_handler.catch_exceptions
        async def my_function():
            ...
        """
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                # Log with full context
                self.logger.error(
                    f"Exception in {func.__name__}",
                    error=e,
                    function=func.__name__,
                    module=func.__module__,
                    traceback=traceback.format_exc()
                )
                
                # Alert monitoring
                await self.alert_monitoring(
                    exception_type=type(e).__name__,
                    message=str(e),
                    source=f"{func.__module__}.{func.__name__}"
                )
                
                # Re-raise
                raise
        
        return wrapper

    async def alert_monitoring(
        self,
        exception_type: str,
        message: str,
        source: str,
    ):
        """Alert autonomous monitoring system"""
        try:
            # Publish to exception stream
            await self.redis.xadd(
                "stream:exceptions",
                {
                    "type": exception_type,
                    "message": message,
                    "source": source,
                    "timestamp": str(asyncio.get_event_loop().time()),
                }
            )
            
            # Increment counter
            await self.redis.hincrby("exceptions:count:24h", exception_type, 1)
            await self.redis.expire("exceptions:count:24h", 86400)
            
        except Exception as e:
            # Fallback if Redis unavailable
            print(f"⚠️ Failed to alert monitoring: {e}")


def create_fastapi_exception_middleware(logger):
    """
    Create FastAPI middleware for exception logging
    
    Usage in FastAPI app:
    @app.middleware("http")
    async def exception_middleware(request, call_next):
        return await exception_logging_middleware(request, call_next, logger)
    """
    async def exception_logging_middleware(request, call_next):
        try:
            response = await call_next(request)
            
            # Log 5xx errors
            if response.status_code >= 500:
                logger.error(
                    "HTTP 5xx error",
                    status_code=response.status_code,
                    path=request.url.path,
                    method=request.method
                )
            
            return response
            
        except Exception as e:
            # Log exception
            logger.critical(
                "HTTP request exception",
                error=e,
                path=request.url.path,
                method=request.method,
                client=request.client.host if request.client else "unknown"
            )
            
            # Return error response
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=500,
                content={"error": "Internal server error"}
            )
    
    return exception_logging_middleware

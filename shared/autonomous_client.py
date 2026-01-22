"""
Autonomous Orchestrator Client

Shared client for services to report errors and request features
from the autonomous orchestrator via Redis Pub/Sub.

Usage:
    from shared.autonomous_client import AutonomousClient
    
    client = AutonomousClient()
    await client.report_error(
        error_type="NULL_REFERENCE",
        file_path="/app/main.py",
        stack_trace="...",
        service="my-service",
    )
"""

from __future__ import annotations

import json
import time
import traceback
from typing import Any, Dict, Optional
import os

try:
    import redis.asyncio as aioredis
except ImportError:
    aioredis = None


class AutonomousClient:
    """Client for communicating with the Autonomous Orchestrator."""

    CHANNELS = {
        "errors": "navigate:events:errors",
        "market": "navigate:events:market",
        "features": "navigate:events:features",
        "health": "navigate:events:health",
    }

    def __init__(self, redis_url: Optional[str] = None) -> None:
        self.redis_url = redis_url or os.getenv(
            "REDIS_URL", "redis://titanium-redis:6379/0"
        )
        self._redis: Optional[aioredis.Redis] = None

    async def _get_redis(self) -> Optional[aioredis.Redis]:
        """Get or create Redis connection."""
        if aioredis is None:
            return None
        
        if self._redis is None:
            try:
                self._redis = await aioredis.from_url(
                    self.redis_url, decode_responses=True
                )
            except Exception as e:
                print(f"⚠️ AutonomousClient: Redis connection failed: {e}")
                return None
        
        return self._redis

    async def report_error(
        self,
        *,
        error_type: str,
        service: str,
        file_path: Optional[str] = None,
        stack_trace: Optional[str] = None,
        severity: str = "HIGH",
        extra_data: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Report an error to the autonomous orchestrator for potential auto-fix.
        
        Args:
            error_type: Type of error (e.g., "NULL_REFERENCE", "IMPORT_ERROR")
            service: Name of the service reporting the error
            file_path: Path to the file where error occurred
            stack_trace: Full stack trace
            severity: LOW, MEDIUM, HIGH, or CRITICAL
            extra_data: Additional context data
        
        Returns:
            True if successfully published, False otherwise
        """
        redis = await self._get_redis()
        if not redis:
            return False
        
        try:
            payload = {
                "event_type": "ERROR_DETECTED",
                "source": service,
                "payload": {
                    "error_type": error_type,
                    "file_path": file_path,
                    "stack_trace": stack_trace,
                    "severity": severity,
                    **(extra_data or {}),
                },
                "timestamp": time.time(),
                "priority": 2 if severity == "CRITICAL" else 4,
            }
            
            await redis.publish(self.CHANNELS["errors"], json.dumps(payload))
            return True
            
        except Exception as e:
            print(f"⚠️ AutonomousClient: Failed to report error: {e}")
            return False

    async def request_feature(
        self,
        *,
        name: str,
        description: str,
        priority: int = 5,
        effort: str = "medium",
        source: str = "api",
    ) -> bool:
        """
        Request a new feature to be developed autonomously.
        
        Args:
            name: Feature name
            description: Feature description
            priority: Priority (1=highest, 10=lowest)
            effort: Estimated effort (small, medium, large)
            source: Source of the request
        
        Returns:
            True if successfully published, False otherwise
        """
        redis = await self._get_redis()
        if not redis:
            return False
        
        try:
            payload = {
                "event_type": "FEATURE_REQUEST",
                "source": source,
                "payload": {
                    "name": name,
                    "description": description,
                    "priority": priority,
                    "effort": effort,
                },
                "timestamp": time.time(),
                "priority": priority,
            }
            
            await redis.publish(self.CHANNELS["features"], json.dumps(payload))
            return True
            
        except Exception as e:
            print(f"⚠️ AutonomousClient: Failed to request feature: {e}")
            return False

    async def report_health(
        self,
        *,
        service: str,
        status: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Report service health status.
        
        Args:
            service: Service name
            status: "healthy" or "unhealthy"
            details: Additional health details
        
        Returns:
            True if successfully published, False otherwise
        """
        redis = await self._get_redis()
        if not redis:
            return False
        
        try:
            payload = {
                "event_type": "HEALTH_CHECK",
                "source": service,
                "payload": {
                    "service": service,
                    "status": status,
                    **(details or {}),
                },
                "timestamp": time.time(),
                "priority": 3 if status == "unhealthy" else 7,
            }
            
            await redis.publish(self.CHANNELS["health"], json.dumps(payload))
            return True
            
        except Exception as e:
            print(f"⚠️ AutonomousClient: Failed to report health: {e}")
            return False

    async def close(self) -> None:
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            self._redis = None


def create_error_handler(service_name: str):
    """
    Create an exception handler that reports errors to the autonomous orchestrator.
    
    Usage:
        from shared.autonomous_client import create_error_handler
        
        handle_error = create_error_handler("my-service")
        
        try:
            # ... code that might fail
        except Exception as e:
            await handle_error(e)
    """
    client = AutonomousClient()
    
    async def handle_error(exception: Exception) -> None:
        """Report exception to autonomous orchestrator."""
        await client.report_error(
            error_type=type(exception).__name__,
            service=service_name,
            stack_trace=traceback.format_exc(),
            severity="HIGH",
        )
    
    return handle_error

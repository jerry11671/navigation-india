"""
Health Watcher - Circuit Breaker and Latency Monitoring.

Monitors provider health and triggers safe-fail when latency exceeds thresholds.
"""

import asyncio
import time
from typing import Dict, Optional, Any, List
from datetime import datetime
from enum import Enum

from domain.interfaces import IGeoEngine, ICacheProvider
from shared.circuit_breaker import get_circuit_breaker, CircuitBreakerOpenError
from shared.logger import logger
from shared.resilience import generate_trace_id, ErrorCodes


class HealthStatus(Enum):
    """Health status enumeration."""
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"


class ProviderHealth:
    """Provider health metrics."""
    
    def __init__(self, provider_name: str):
        """
        Initialize provider health tracker.
        
        Args:
            provider_name: Provider name (e.g., "osrm", "redis")
        """
        self.provider_name = provider_name
        self.latency_history: List[float] = []
        self.error_count = 0
        self.success_count = 0
        self.last_check: Optional[datetime] = None
        self.status = HealthStatus.HEALTHY
        self.circuit_breaker = get_circuit_breaker(provider_name, logger=logger)
    
    def record_latency(self, latency_ms: float):
        """
        Record latency measurement.
        
        Args:
            latency_ms: Latency in milliseconds
        """
        self.latency_history.append(latency_ms)
        # Keep only last 100 measurements
        if len(self.latency_history) > 100:
            self.latency_history = self.latency_history[-100:]
        
        self.last_check = datetime.utcnow()
    
    def record_success(self):
        """Record successful operation."""
        self.success_count += 1
        self.status = HealthStatus.HEALTHY
    
    def record_error(self):
        """Record failed operation."""
        self.error_count += 1
        if self.error_count > 5:
            self.status = HealthStatus.UNHEALTHY
    
    def get_avg_latency(self) -> float:
        """
        Get average latency.
        
        Returns:
            Average latency in milliseconds
        """
        if not self.latency_history:
            return 0.0
        return sum(self.latency_history) / len(self.latency_history)
    
    def get_max_latency(self) -> float:
        """
        Get maximum latency.
        
        Returns:
            Maximum latency in milliseconds
        """
        if not self.latency_history:
            return 0.0
        return max(self.latency_history)


class HealthWatcher:
    """
    Health Watcher for monitoring provider health and latency.
    
    Triggers safe-fail when latency exceeds 500ms threshold.
    """
    
    def __init__(self, logger_instance):
        """
        Initialize Health Watcher.
        
        Args:
            logger_instance: Logger instance
        """
        self.logger = logger_instance
        self.providers: Dict[str, ProviderHealth] = {}
        self.latency_threshold_ms = 500.0  # 500ms threshold
        self.watch_interval = 30.0  # Check every 30 seconds
        self.watch_task: Optional[asyncio.Task] = None
    
    def register_provider(self, provider_name: str, provider: Any):
        """
        Register a provider for health monitoring.
        
        Args:
            provider_name: Provider name
            provider: Provider instance (must have ping() and get_latency() methods)
        """
        self.providers[provider_name] = ProviderHealth(provider_name)
        self.providers[provider_name].provider = provider
        self.logger.info(f"Registered provider for health monitoring: {provider_name}")
    
    async def check_provider_health(self, provider_name: str) -> HealthStatus:
        """
        Check health of a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            Health status
        """
        if provider_name not in self.providers:
            return HealthStatus.UNHEALTHY
        
        provider_health = self.providers[provider_name]
        provider = provider_health.provider
        
        try:
            # Check if provider has get_latency method
            if hasattr(provider, "get_latency"):
                latency_ms = await provider.get_latency()
                provider_health.record_latency(latency_ms)
                
                # Check latency threshold
                if latency_ms > self.latency_threshold_ms:
                    self.logger.warning(
                        f"Provider {provider_name} latency {latency_ms:.2f}ms "
                        f"exceeds threshold {self.latency_threshold_ms}ms"
                    )
                    provider_health.status = HealthStatus.DEGRADED
                    return HealthStatus.DEGRADED
            
            # Check ping
            if hasattr(provider, "ping"):
                is_healthy = await provider.ping()
                if is_healthy:
                    provider_health.record_success()
                    return HealthStatus.HEALTHY
                else:
                    provider_health.record_error()
                    return HealthStatus.UNHEALTHY
            
            return HealthStatus.HEALTHY
            
        except Exception as e:
            self.logger.error(f"Health check failed for {provider_name}: {e}")
            provider_health.record_error()
            return HealthStatus.UNHEALTHY
    
    async def watch_loop(self):
        """
        Background task to continuously monitor provider health.
        """
        self.logger.info("Health Watcher started")
        
        while True:
            try:
                for provider_name in list(self.providers.keys()):
                    status = await self.check_provider_health(provider_name)
                    
                    if status == HealthStatus.DEGRADED:
                        # Log warning but don't trigger circuit breaker
                        self.logger.warning(
                            f"Provider {provider_name} is DEGRADED "
                            f"(avg_latency: {self.providers[provider_name].get_avg_latency():.2f}ms)"
                        )
                    elif status == HealthStatus.UNHEALTHY:
                        # Trigger circuit breaker
                        self.logger.critical(
                            f"Provider {provider_name} is UNHEALTHY, triggering circuit breaker"
                        )
                
                await asyncio.sleep(self.watch_interval)
                
            except Exception as e:
                self.logger.error(f"Error in health watch loop: {e}")
                await asyncio.sleep(self.watch_interval)
    
    def start_watching(self):
        """Start health monitoring."""
        if self.watch_task is None or self.watch_task.done():
            self.watch_task = asyncio.create_task(self.watch_loop())
    
    def stop_watching(self):
        """Stop health monitoring."""
        if self.watch_task:
            self.watch_task.cancel()
    
    def get_provider_health(self, provider_name: str) -> Optional[Dict[str, Any]]:
        """
        Get health metrics for a provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            Health metrics dict
        """
        if provider_name not in self.providers:
            return None
        
        provider_health = self.providers[provider_name]
        
        return {
            "provider_name": provider_name,
            "status": provider_health.status.value,
            "avg_latency_ms": provider_health.get_avg_latency(),
            "max_latency_ms": provider_health.get_max_latency(),
            "error_count": provider_health.error_count,
            "success_count": provider_health.success_count,
            "last_check": provider_health.last_check.isoformat() if provider_health.last_check else None,
            "circuit_breaker_state": provider_health.circuit_breaker.get_stats()
        }
    
    def get_all_health(self) -> Dict[str, Dict[str, Any]]:
        """
        Get health metrics for all providers.
        
        Returns:
            Dictionary of provider health metrics
        """
        return {
            name: self.get_provider_health(name)
            for name in self.providers.keys()
        }


async def safe_fail_with_latency_check(
    provider: Any,
    provider_name: str,
    operation: callable,
    health_watcher: Optional[HealthWatcher] = None,
    trace_id: Optional[str] = None
) -> Any:
    """
    Execute operation with latency-based safe-fail.
    
    If latency exceeds 500ms, returns safe-fail response.
    
    Args:
        provider: Provider instance
        provider_name: Provider name
        operation: Async operation to execute
        health_watcher: Health watcher instance
        trace_id: Trace ID for logging
        
    Returns:
        Operation result or safe-fail response
    """
    if not trace_id:
        trace_id = generate_trace_id()
    
    # Check latency if provider supports it
    if hasattr(provider, "get_latency") and health_watcher:
        try:
            latency_ms = await provider.get_latency()
            
            if latency_ms > 500.0:  # 500ms threshold
                logger.warning(
                    f"Provider {provider_name} latency {latency_ms:.2f}ms exceeds 500ms, "
                    f"safe-failing request (trace_id: {trace_id})"
                )
                
                from shared.resilience import create_degraded_response, ErrorCodes
                
                return {
                    "status": "DEGRADED",
                    "error_code": f"NAV_{provider_name.upper()}_HIGH_LATENCY",
                    "message": "Service is experiencing high latency. Please try again in a moment.",
                    "action_item": "Please wait 30 seconds and retry.",
                    "internal_ref": trace_id,
                    "service": provider_name,
                    "latency_ms": latency_ms
                }
        except Exception as e:
            logger.warning(f"Failed to check latency for {provider_name}: {e}")
    
    # Execute operation
    try:
        return await operation()
    except Exception as e:
        logger.error(f"Operation failed for {provider_name}: {e}")
        raise


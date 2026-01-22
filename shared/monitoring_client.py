"""
Custom Monitoring Client
Easy integration helper for all services to report metrics and errors
Replaces Prometheus/Grafana/Sentry integrations
"""
import httpx
import asyncio
import traceback
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum
import os


class MetricType(str, Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"


class Breadcrumb:
    """User action trail for error context (like Sentry breadcrumbs)"""
    
    def __init__(self, category: str, message: str, level: str = "info", data: Optional[Dict] = None):
        self.category = category  # navigation, http, user_action, etc.
        self.message = message
        self.level = level  # debug, info, warning, error
        self.data = data or {}
        self.timestamp = datetime.utcnow().isoformat()


class MonitoringClient:
    """Simple client for custom monitoring system"""
    
    def __init__(
        self,
        service_name: str,
        monitoring_url: Optional[str] = None,
        error_tracking_url: Optional[str] = None,
        enabled: bool = True
    ):
        self.service_name = service_name
        self.monitoring_url = monitoring_url or os.getenv(
            "MONITORING_SERVICE_URL",
            "http://monitoring-service:8090"
        )
        self.error_tracking_url = error_tracking_url or os.getenv(
            "ERROR_TRACKING_URL",
            "http://error-tracking-service:8091"
        )
        self.enabled = enabled
        self._metrics_queue = []
        self._errors_queue = []
        self._batch_size = 10
        self._flush_interval = 5  # seconds
        self._breadcrumbs = []  # Store last 50 breadcrumbs
        self._max_breadcrumbs = 50
    
    async def start_background_flush(self):
        """Start background task to flush queued metrics/errors"""
        while True:
            await asyncio.sleep(self._flush_interval)
            await self.flush()
    
    async def record_metric(
        self,
        metric_name: str,
        value: float,
        metric_type: MetricType = MetricType.GAUGE,
        labels: Optional[Dict[str, str]] = None
    ):
        """Record a custom metric"""
        if not self.enabled:
            return
        
        self._metrics_queue.append({
            "service": self.service_name,
            "metric_name": metric_name,
            "metric_type": metric_type.value,
            "value": value,
            "labels": labels or {},
            "timestamp": datetime.utcnow().isoformat()
        })
        
        if len(self._metrics_queue) >= self._batch_size:
            await self.flush_metrics()
    
    def add_breadcrumb(
        self,
        category: str,
        message: str,
        level: str = "info",
        data: Optional[Dict] = None
    ):
        """Add breadcrumb for error context trail"""
        breadcrumb = Breadcrumb(category, message, level, data)
        self._breadcrumbs.append(breadcrumb)
        
        # Keep only last 50 breadcrumbs
        if len(self._breadcrumbs) > self._max_breadcrumbs:
            self._breadcrumbs.pop(0)
    
    def clear_breadcrumbs(self):
        """Clear all breadcrumbs"""
        self._breadcrumbs.clear()
    
    async def report_error(
        self,
        error: Exception,
        user_id: Optional[int] = None,
        request_data: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        """Report an error with breadcrumb trail"""
        if not self.enabled:
            return
        
        # Add breadcrumbs to context
        if context is None:
            context = {}
        
        context["breadcrumbs"] = [
            {
                "category": b.category,
                "message": b.message,
                "level": b.level,
                "data": b.data,
                "timestamp": b.timestamp
            }
            for b in self._breadcrumbs
        ]
        
        self._errors_queue.append({
            "service": self.service_name,
            "error_type": type(error).__name__,
            "message": str(error),
            "stack_trace": traceback.format_exc(),
            "user_id": user_id,
            "request_data": request_data,
            "context": context
        })
        
        if len(self._errors_queue) >= self._batch_size:
            await self.flush_errors()
    
    async def increment_counter(self, counter_name: str, value: float = 1.0):
        """Increment a counter metric"""
        await self.record_metric(counter_name, value, MetricType.COUNTER)
    
    async def set_gauge(self, gauge_name: str, value: float):
        """Set a gauge metric"""
        await self.record_metric(gauge_name, value, MetricType.GAUGE)
    
    async def record_histogram(self, histogram_name: str, value: float):
        """Record a histogram value"""
        await self.record_metric(histogram_name, value, MetricType.HISTOGRAM)
    
    async def flush_metrics(self):
        """Flush queued metrics to monitoring service"""
        if not self._metrics_queue:
            return
        
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Send in batch
                for metric in self._metrics_queue:
                    await client.post(
                        f"{self.monitoring_url}/metrics/record",
                        json=metric
                    )
            
            self._metrics_queue.clear()
        except Exception as e:
            print(f"Failed to flush metrics: {e}")
    
    async def flush_errors(self):
        """Flush queued errors to error tracking service"""
        if not self._errors_queue:
            return
        
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Send in batch
                for error in self._errors_queue:
                    await client.post(
                        f"{self.error_tracking_url}/errors/report",
                        json=error
                    )
            
            self._errors_queue.clear()
        except Exception as e:
            print(f"Failed to flush errors: {e}")
    
    async def flush(self):
        """Flush all queued data"""
        await self.flush_metrics()
        await self.flush_errors()


# Decorator for automatic metric recording
def track_performance(metric_name: str):
    """Decorator to track function performance"""
    def decorator(func):
        async def wrapper(self, *args, **kwargs):
            start_time = datetime.utcnow()
            try:
                result = await func(self, *args, **kwargs)
                
                # Record success
                if hasattr(self, 'monitoring'):
                    duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                    await self.monitoring.record_histogram(
                        f"{metric_name}_duration_ms",
                        duration_ms
                    )
                    await self.monitoring.increment_counter(f"{metric_name}_total")
                
                return result
            except Exception as e:
                # Record error
                if hasattr(self, 'monitoring'):
                    await self.monitoring.increment_counter(f"{metric_name}_errors_total")
                    await self.monitoring.report_error(e)
                raise
        
        return wrapper
    return decorator


# Context manager for tracking operations
class track_operation:
    """Context manager for tracking operations"""
    
    def __init__(
        self,
        monitoring: MonitoringClient,
        operation_name: str,
        labels: Optional[Dict[str, str]] = None
    ):
        self.monitoring = monitoring
        self.operation_name = operation_name
        self.labels = labels or {}
        self.start_time = None
    
    async def __aenter__(self):
        self.start_time = datetime.utcnow()
        await self.monitoring.increment_counter(
            f"{self.operation_name}_started",
            labels=self.labels
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        duration_ms = (datetime.utcnow() - self.start_time).total_seconds() * 1000
        
        await self.monitoring.record_histogram(
            f"{self.operation_name}_duration_ms",
            duration_ms,
            labels=self.labels
        )
        
        if exc_type is None:
            await self.monitoring.increment_counter(
                f"{self.operation_name}_success",
                labels=self.labels
            )
        else:
            await self.monitoring.increment_counter(
                f"{self.operation_name}_failed",
                labels=self.labels
            )
            await self.monitoring.report_error(exc_val)
        
        return False  # Don't suppress exceptions


# Factory for easy initialization
def create_monitoring_client(service_name: str) -> MonitoringClient:
    """Create monitoring client with environment-based configuration"""
    
    enabled = os.getenv("MONITORING_ENABLED", "true").lower() == "true"
    
    client = MonitoringClient(
        service_name=service_name,
        enabled=enabled
    )
    
    return client


# Example usage template
"""
# In your service's main.py:

from shared.monitoring_client import create_monitoring_client, track_operation

# Initialize monitoring
monitoring = create_monitoring_client("my-service")

# Start background flush task
@app.on_event("startup")
async def startup():
    asyncio.create_task(monitoring.start_background_flush())

# Track metrics
@app.get("/endpoint")
async def my_endpoint():
    async with track_operation(monitoring, "endpoint_processing"):
        # Your code here
        await monitoring.set_gauge("active_connections", 42)
        return {"status": "ok"}

# Report errors
try:
    result = await risky_operation()
except Exception as e:
    await monitoring.report_error(e, user_id=123, context={"operation": "risky"})
    raise
"""

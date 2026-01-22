"""
Centralized Instrumentation - Prometheus metrics for all agents.

Defines global metrics used by all agents with MetricsFactory to avoid
process-state conflicts in multi-worker setups.
"""

import os
from typing import Optional, Dict, Any
from prometheus_client import (
    Counter, Gauge, Histogram, Info, CollectorRegistry, generate_latest,
    CONTENT_TYPE_LATEST, REGISTRY
)
from prometheus_client.multiprocess import MultiProcessCollector
from prometheus_client import values


# ============================================================================
# Global Metrics Definitions
# ============================================================================

# HTTP Requests Counter
# Labels: agent_name, endpoint, method, status_code
HTTP_REQUESTS_TOTAL = Counter(
    'navigate_http_requests_total',
    'Total number of HTTP requests across all agents',
    ['agent_name', 'endpoint', 'method', 'status_code']
)

# Agent Heartbeat Gauge
# Labels: agent_name, instance_id
# Value: 0 = down, 1 = up
AGENT_HEARTBEAT = Gauge(
    'navigate_agent_heartbeat',
    'Agent liveness indicator (0 = down, 1 = up)',
    ['agent_name', 'instance_id']
)

# BAU Success Rate Counter
# Labels: agent_name, task_type, status (success/failure)
BAU_SUCCESS_RATE = Counter(
    'navigate_bau_success_rate',
    'Business-As-Usual task success/failure counter',
    ['agent_name', 'task_type', 'status']
)

# Request Duration Histogram
# Labels: agent_name, endpoint, method
REQUEST_DURATION_SECONDS = Histogram(
    'navigate_request_duration_seconds',
    'HTTP request duration in seconds',
    ['agent_name', 'endpoint', 'method'],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)

# Active Connections Gauge
# Labels: agent_name, connection_type
ACTIVE_CONNECTIONS = Gauge(
    'navigate_active_connections',
    'Number of active connections',
    ['agent_name', 'connection_type']
)

# Queue Size Gauge
# Labels: agent_name, queue_name
QUEUE_SIZE = Gauge(
    'navigate_queue_size',
    'Size of processing queues',
    ['agent_name', 'queue_name']
)

# Error Counter
# Labels: agent_name, error_type, error_code
ERRORS_TOTAL = Counter(
    'navigate_errors_total',
    'Total number of errors',
    ['agent_name', 'error_type', 'error_code']
)

# Business Metrics
# Ride Requests Counter
RIDE_REQUESTS_TOTAL = Counter(
    'navigate_ride_requests_total',
    'Total number of ride requests',
    ['agent_name', 'status']
)

# Bids Counter
BIDS_TOTAL = Counter(
    'navigate_bids_total',
    'Total number of bids',
    ['agent_name', 'status']
)

# Cancellations Counter
CANCELLATIONS_TOTAL = Counter(
    'navigate_cancellations_total',
    'Total number of cancellations',
    ['agent_name', 'actor', 'reason_code']
)

# Subscription Metrics
SUBSCRIPTIONS_TOTAL = Counter(
    'navigate_subscriptions_total',
    'Total number of subscriptions',
    ['agent_name', 'tier', 'status']
)

# Feature Usage Counter
FEATURE_USAGE_TOTAL = Counter(
    'navigate_feature_usage_total',
    'Total feature usage',
    ['agent_name', 'feature_name', 'tier']
)


# ============================================================================
# Geographic & Traffic Metrics (Hierarchical Drill-Down)
# ============================================================================

# Ride Flow Counter with hierarchical geographic labels
# Labels: state, city, neighborhood, status
MAPS_RIDE_REQUESTS_TOTAL = Counter(
    'maps_ride_requests_total',
    'Total ride requests by geographic hierarchy',
    ['state', 'city', 'neighborhood', 'status']
)

# Active Users Gauge with geographic and tier labels
# Labels: state, city, tier
MAPS_ACTIVE_USERS_TOTAL = Gauge(
    'maps_active_users_total',
    'Active users by geographic location and subscription tier',
    ['state', 'city', 'tier']
)

# Ride Booking Timestamp Histogram for rush hour analysis
# Labels: state, city, neighborhood
# Buckets: Hourly buckets (0-23) and minute-level precision for peak detection
MAPS_RIDE_BOOKING_TIMESTAMP = Histogram(
    'maps_ride_booking_timestamp',
    'Ride booking timestamp histogram for rush hour analysis',
    ['state', 'city', 'neighborhood'],
    buckets=(
        0, 1, 2, 3, 4, 5, 6, 7, 
        8, 8.25, 8.5, 8.75, 
        9, 9.25, 9.5, 9.75, 
        10, 11, 12, 13, 14, 15, 16, 
        17, 17.25, 17.5, 17.75, 
        18, 18.25, 18.5, 18.75, 
        19, 20, 21, 22, 23
    )
)

# City Inflow/Outflow Gauge for driver movement tracking
# Labels: state, city, direction (in/out)
# Positive values = drivers entering, Negative values = drivers leaving
MAPS_CITY_INFLOW_DRIVERS = Gauge(
    'maps_city_inflow_drivers',
    'Driver inflow/outflow for cities (positive = entering, negative = leaving)',
    ['state', 'city', 'direction']
)

# Ride Density Gauge for real-time traffic intensity
# Labels: state, city, neighborhood
MAPS_RIDE_DENSITY = Gauge(
    'maps_ride_density',
    'Current ride density (active rides per square km)',
    ['state', 'city', 'neighborhood']
)

# Average Wait Time Gauge
# Labels: state, city, neighborhood
MAPS_AVERAGE_WAIT_TIME = Gauge(
    'maps_average_wait_time_seconds',
    'Average wait time for ride matching in seconds',
    ['state', 'city', 'neighborhood']
)

# Driver Availability Gauge
# Labels: state, city, neighborhood
MAPS_DRIVER_AVAILABILITY = Gauge(
    'maps_driver_availability',
    'Number of available drivers',
    ['state', 'city', 'neighborhood']
)


# ============================================================================
# Metrics Factory
# ============================================================================

class MetricsFactory:
    """
    Factory for initializing Prometheus metrics without process-state conflicts.
    
    Supports both single-process and multi-process (Gunicorn) setups.
    """
    
    _registry: Optional[CollectorRegistry] = None
    
    @staticmethod
    def get_registry() -> CollectorRegistry:
        """
        Get or create Prometheus registry.
        
        In multi-process setups, uses MultiProcessCollector.
        In single-process setups, uses default REGISTRY.
        
        Returns:
            CollectorRegistry instance
        """
        if MetricsFactory._registry is None:
            # Check if we're in a multi-process environment
            prometheus_multiproc_dir = os.getenv('PROMETHEUS_MULTIPROC_DIR')
            
            if prometheus_multiproc_dir:
                # Multi-process mode (Gunicorn)
                MetricsFactory._registry = CollectorRegistry()
                MultiProcessCollector(MetricsFactory._registry)
            else:
                # Single-process mode
                MetricsFactory._registry = REGISTRY
        
        return MetricsFactory._registry
    
    @staticmethod
    def initialize_agent_metrics(agent_name: str, instance_id: Optional[str] = None):
        """
        Initialize agent-specific metrics.
        
        Sets up heartbeat and initializes agent labels.
        
        Args:
            agent_name: Agent name (e.g., 'matchmaker', 'treasurer')
            instance_id: Optional instance identifier (for multi-instance deployments)
        """
        if instance_id is None:
            instance_id = os.getenv('HOSTNAME', 'default')
        
        # Set agent heartbeat to 1 (alive)
        AGENT_HEARTBEAT.labels(
            agent_name=agent_name,
            instance_id=instance_id
        ).set(1)
    
    @staticmethod
    def record_http_request(
        agent_name: str,
        endpoint: str,
        method: str,
        status_code: int
    ):
        """
        Record HTTP request metric.
        
        Args:
            agent_name: Agent name
            endpoint: Endpoint path
            method: HTTP method
            status_code: HTTP status code
        """
        HTTP_REQUESTS_TOTAL.labels(
            agent_name=agent_name,
            endpoint=endpoint,
            method=method,
            status_code=str(status_code)
        ).inc()
    
    @staticmethod
    def record_bau_task(
        agent_name: str,
        task_type: str,
        success: bool
    ):
        """
        Record BAU task success/failure.
        
        Args:
            agent_name: Agent name
            task_type: Type of task (e.g., 'auction', 'payment', 'archive')
            success: True if successful, False otherwise
        """
        status = 'success' if success else 'failure'
        BAU_SUCCESS_RATE.labels(
            agent_name=agent_name,
            task_type=task_type,
            status=status
        ).inc()
    
    @staticmethod
    def record_error(
        agent_name: str,
        error_type: str,
        error_code: str
    ):
        """
        Record error metric.
        
        Args:
            agent_name: Agent name
            error_type: Type of error (e.g., 'validation', 'network', 'business')
            error_code: Error code
        """
        ERRORS_TOTAL.labels(
            agent_name=agent_name,
            error_type=error_type,
            error_code=error_code
        ).inc()
    
    @staticmethod
    def set_queue_size(agent_name: str, queue_name: str, size: int):
        """
        Set queue size metric.
        
        Args:
            agent_name: Agent name
            queue_name: Queue name
            size: Current queue size
        """
        QUEUE_SIZE.labels(
            agent_name=agent_name,
            queue_name=queue_name
        ).set(size)
    
    @staticmethod
    def set_active_connections(agent_name: str, connection_type: str, count: int):
        """
        Set active connections metric.
        
        Args:
            agent_name: Agent name
            connection_type: Type of connection (e.g., 'redis', 'postgres', 'websocket')
            count: Number of active connections
        """
        ACTIVE_CONNECTIONS.labels(
            agent_name=agent_name,
            connection_type=connection_type
        ).set(count)
    
    @staticmethod
    def update_heartbeat(agent_name: str, instance_id: Optional[str] = None, alive: bool = True):
        """
        Update agent heartbeat.
        
        Args:
            agent_name: Agent name
            instance_id: Optional instance identifier
            alive: True if agent is alive, False otherwise
        """
        if instance_id is None:
            instance_id = os.getenv('HOSTNAME', 'default')
        
        value = 1 if alive else 0
        AGENT_HEARTBEAT.labels(
            agent_name=agent_name,
            instance_id=instance_id
        ).set(value)
    
    @staticmethod
    def get_metrics() -> bytes:
        """
        Get Prometheus metrics in text format.
        
        Returns:
            Metrics in Prometheus text format
        """
        registry = MetricsFactory.get_registry()
        return generate_latest(registry)
    
    @staticmethod
    def record_ride_request(
        state: str,
        city: str,
        neighborhood: str,
        status: str
    ):
        """
        Record ride request with geographic hierarchy.
        
        Args:
            state: State name (e.g., 'California', 'New York')
            city: City name (e.g., 'San Francisco', 'Los Angeles')
            neighborhood: Neighborhood name (e.g., 'Mission District', 'Downtown')
            status: Request status (e.g., 'OPEN', 'BOOKED', 'CANCELLED')
        """
        MAPS_RIDE_REQUESTS_TOTAL.labels(
            state=state,
            city=city,
            neighborhood=neighborhood,
            status=status
        ).inc()
    
    @staticmethod
    def set_active_users(
        state: str,
        city: str,
        tier: str,
        count: int
    ):
        """
        Set active users count by geographic location and tier.
        
        Args:
            state: State name
            city: City name
            tier: Subscription tier (e.g., 'Basic', 'Premium', 'Enterprise')
            count: Number of active users
        """
        MAPS_ACTIVE_USERS_TOTAL.labels(
            state=state,
            city=city,
            tier=tier
        ).set(count)
    
    @staticmethod
    def record_booking_timestamp(
        state: str,
        city: str,
        neighborhood: str,
        hour_of_day: float
    ):
        """
        Record ride booking timestamp for rush hour analysis.
        
        Args:
            state: State name
            city: City name
            neighborhood: Neighborhood name
            hour_of_day: Hour of day as float (0.0-23.99, e.g., 8.5 = 8:30 AM)
        """
        MAPS_RIDE_BOOKING_TIMESTAMP.labels(
            state=state,
            city=city,
            neighborhood=neighborhood
        ).observe(hour_of_day)
    
    @staticmethod
    def update_city_inflow(
        state: str,
        city: str,
        direction: str,
        count: int
    ):
        """
        Update driver inflow/outflow for a city.
        
        Args:
            state: State name
            city: City name
            direction: 'in' for entering, 'out' for leaving
            count: Number of drivers (positive for inflow, negative for outflow)
        """
        MAPS_CITY_INFLOW_DRIVERS.labels(
            state=state,
            city=city,
            direction=direction
        ).set(count)
    
    @staticmethod
    def set_ride_density(
        state: str,
        city: str,
        neighborhood: str,
        density: float
    ):
        """
        Set ride density (active rides per square km).
        
        Args:
            state: State name
            city: City name
            neighborhood: Neighborhood name
            density: Rides per square kilometer
        """
        MAPS_RIDE_DENSITY.labels(
            state=state,
            city=city,
            neighborhood=neighborhood
        ).set(density)
    
    @staticmethod
    def set_average_wait_time(
        state: str,
        city: str,
        neighborhood: str,
        wait_time_seconds: float
    ):
        """
        Set average wait time for ride matching.
        
        Args:
            state: State name
            city: City name
            neighborhood: Neighborhood name
            wait_time_seconds: Average wait time in seconds
        """
        MAPS_AVERAGE_WAIT_TIME.labels(
            state=state,
            city=city,
            neighborhood=neighborhood
        ).set(wait_time_seconds)
    
    @staticmethod
    def set_driver_availability(
        state: str,
        city: str,
        neighborhood: str,
        count: int
    ):
        """
        Set driver availability count.
        
        Args:
            state: State name
            city: City name
            neighborhood: Neighborhood name
            count: Number of available drivers
        """
        MAPS_DRIVER_AVAILABILITY.labels(
            state=state,
            city=city,
            neighborhood=neighborhood
        ).set(count)


# ============================================================================
# FastAPI Integration Helper
# ============================================================================

def setup_prometheus_instrumentation(
    app,
    agent_name: str,
    metric_namespace: str = 'navigate',
    expose_endpoint: bool = True,
    endpoint_path: str = '/metrics'
):
    """
    Setup Prometheus instrumentation for FastAPI app.
    """
    try:
        from prometheus_fastapi_instrumentator import Instrumentator
        
        # ✅ FIX: Initialize without invalid arguments
        instrumentator = Instrumentator()
        
        # Instrument the app
        instrumentator.instrument(app)
        
        # Expose metrics endpoint
        if expose_endpoint:
            instrumentator.expose(app, endpoint=endpoint_path)
        
        # Initialize agent metrics
        MetricsFactory.initialize_agent_metrics(agent_name)
        
        return instrumentator
        
    except ImportError:
        # Fallback if prometheus-fastapi-instrumentator is not installed
        from fastapi import Response
        from shared.logger import logger
        
        logger.warning(
            "prometheus-fastapi-instrumentator not installed. "
            "Install it with: pip install prometheus-fastapi-instrumentator"
        )
        
        # Manual metrics endpoint
        @app.get(endpoint_path)
        async def metrics_endpoint():
            """Prometheus metrics endpoint."""
            return Response(
                content=MetricsFactory.get_metrics(),
                media_type=CONTENT_TYPE_LATEST
            )
        
        # Initialize agent metrics
        MetricsFactory.initialize_agent_metrics(agent_name)
        
        return None


# ============================================================================
# Custom Middleware for Additional Metrics
# ============================================================================

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import time


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Custom middleware for recording additional metrics.
    
    Records request duration and custom metrics.
    """
    
    def __init__(self, app, agent_name: str):
        """
        Initialize metrics middleware.
        
        Args:
            app: FastAPI application
            agent_name: Agent name for metrics labels
        """
        super().__init__(app)
        self.agent_name = agent_name
    
    async def dispatch(self, request: Request, call_next):
        """Process request and record metrics."""
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Record metrics
        endpoint = request.url.path
        method = request.method
        status_code = response.status_code
        
        # Record HTTP request
        MetricsFactory.record_http_request(
            agent_name=self.agent_name,
            endpoint=endpoint,
            method=method,
            status_code=status_code
        )
        
        # Record request duration
        REQUEST_DURATION_SECONDS.labels(
            agent_name=self.agent_name,
            endpoint=endpoint,
            method=method
        ).observe(duration)
        
        # Record errors
        if status_code >= 400:
            error_type = 'client_error' if status_code < 500 else 'server_error'
            MetricsFactory.record_error(
                agent_name=self.agent_name,
                error_type=error_type,
                error_code=str(status_code)
            )
        
        return response

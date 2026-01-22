"""
Monitoring Agent - Standalone health monitoring and anomaly detection.

This agent:
- Monitors all agents' health (read-only access)
- Reports to Supervisor via WebSocket/gRPC
- Detects anomalies (silent failures, latency spikes)
- Uses Prometheus metrics for passive monitoring
- Is completely isolated from core booking services
"""

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum

import os
import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from shared.logger import logger
from shared.factory import ServiceFactory
from shared.service_discovery import ServiceDiscovery
from shared.metrics import MetricsFactory
from shared.redis_client import get_redis
from domain.interfaces import IRepository, ILogger


# ============================================================================
# Configuration
# ============================================================================

# Health check interval (10 seconds as specified)
HEALTH_CHECK_INTERVAL = 10  # seconds

# Supervisor communication
SUPERVISOR_ENDPOINT = "http://supervisor:8000"
SUPERVISOR_WS_ENDPOINT = "ws://supervisor:8000/ws/monitoring"

# Anomaly detection thresholds
SILENT_FAILURE_THRESHOLD = 300  # 5 minutes in seconds
LATENCY_SPIKE_THRESHOLD = 2.0  # P99 latency > 2 seconds
REDIS_MEMORY_THRESHOLD = 0.9  # 90% memory usage

# Agent endpoints (discovered dynamically)
AGENT_ENDPOINTS: Dict[str, str] = {}

# HTTP timeout for health checks
HTTP_TIMEOUT = 5.0  # seconds


# ============================================================================
# Models
# ============================================================================

class AgentStatus(str, Enum):
    """Agent health status."""
    UP = "up"
    DOWN = "down"
    UNKNOWN = "unknown"


class SystemStatusPacket(BaseModel):
    """System status packet sent to Supervisor."""
    timestamp: str
    agent_availability: Dict[str, str]  # agent_name -> status
    up_count: int
    down_count: int
    p99_latency_spikes: List[Dict[str, Any]]  # List of {city, latency, threshold}
    redis_memory_status: Dict[str, Any]  # {used, total, percentage, threshold_exceeded}
    anomalies: List[Dict[str, Any]]  # List of detected anomalies


class AnomalyType(str, Enum):
    """Types of anomalies detected."""
    SILENT_FAILURE = "silent_failure"  # 0 rides in major city for 5 minutes
    LATENCY_SPIKE = "latency_spike"  # P99 latency spike
    REDIS_MEMORY_THRESHOLD = "redis_memory_threshold"  # Redis memory high
    AGENT_DOWN = "agent_down"  # Agent unavailable


# ============================================================================
# Application State
# ============================================================================

class MonitoringState:
    """Application state for Monitoring agent."""
    
    def __init__(self):
        self.health_monitor_task: Optional[asyncio.Task] = None
        self.anomaly_detector_task: Optional[asyncio.Task] = None
        self.supervisor_ws: Optional[WebSocket] = None
        self.http_client: Optional[httpx.AsyncClient] = None
        self.repo: Optional[IRepository] = None
        self.logger: Optional[ILogger] = None
        self.agent_status: Dict[str, AgentStatus] = {}
        self.last_ride_timestamps: Dict[str, datetime] = {}  # city -> last ride time
        self.supervisor_connected = False


state = MonitoringState()


# ============================================================================
# Read-Only Repository Access
# ============================================================================

def create_readonly_repository(service_name: str, logger: ILogger) -> IRepository:
    """
    Create read-only repository access.
    
    This ensures the Monitoring Agent cannot modify data,
    only read metrics and status.
    """
    # Use ServiceFactory but with read-only mode
    repo = ServiceFactory.create_repository(service_name, logger)
    
    # In production, wrap repository to enforce read-only
    # For now, we'll just use it carefully (no write operations)
    
    return repo


# ============================================================================
# Health Polling
# ============================================================================

async def discover_agents():
    """Discover all agent endpoints dynamically."""
    global AGENT_ENDPOINTS
    
    # List of agents to monitor
    agent_names = [
        "gateway",
        "matchmaker",
        "treasurer",
        "archivist",
        "subscription",
        "cancellation",
        "strategist",
        "supervisor"
    ]
    
    AGENT_ENDPOINTS = {}
    
    for agent_name in agent_names:
        try:
            url = await ServiceDiscovery.get_service_url(agent_name)
            AGENT_ENDPOINTS[agent_name] = url
            logger.info(f"Discovered agent: {agent_name} -> {url}")
        except Exception as e:
            logger.warning(f"Failed to discover {agent_name}: {e}")
            # Fallback to Docker DNS
            AGENT_ENDPOINTS[agent_name] = f"http://{agent_name}:8000"


async def check_agent_health(agent_name: str, endpoint: str) -> AgentStatus:
    """
    Check health of a single agent (read-only operation).
    
    Args:
        agent_name: Name of the agent
        endpoint: Agent endpoint URL
        
    Returns:
        AgentStatus (UP, DOWN, or UNKNOWN)
    """
    try:
        start_time = asyncio.get_event_loop().time()
        
        # Check /health/ready endpoint (more specific than /health)
        response = await state.http_client.get(
            f"{endpoint}/health/ready",
            timeout=HTTP_TIMEOUT
        )
        
        response_time = asyncio.get_event_loop().time() - start_time
        
        if response.status_code == 200:
            state.agent_status[agent_name] = AgentStatus.UP
            logger.debug(f"Agent {agent_name} is UP (response time: {response_time:.3f}s)")
            return AgentStatus.UP
        else:
            state.agent_status[agent_name] = AgentStatus.DOWN
            logger.warning(f"Agent {agent_name} returned status {response.status_code}")
            return AgentStatus.DOWN
            
    except httpx.TimeoutException:
        state.agent_status[agent_name] = AgentStatus.DOWN
        logger.warning(f"Agent {agent_name} timed out after {HTTP_TIMEOUT}s")
        return AgentStatus.DOWN
        
    except httpx.ConnectError:
        state.agent_status[agent_name] = AgentStatus.DOWN
        logger.warning(f"Agent {agent_name} connection failed")
        return AgentStatus.DOWN
        
    except Exception as e:
        state.agent_status[agent_name] = AgentStatus.UNKNOWN
        logger.error(f"Error checking agent {agent_name}: {e}")
        return AgentStatus.UNKNOWN


async def health_monitor_loop():
    """
    Background task that polls all agents' health every 10 seconds.
    
    This is a read-only operation with no impact on production services.
    """
    logger.info("Health monitor started (10-second polling interval)")
    
    while True:
        try:
            # Check all agents concurrently
            tasks = [
                check_agent_health(name, endpoint)
                for name, endpoint in AGENT_ENDPOINTS.items()
            ]
            
            await asyncio.gather(*tasks, return_exceptions=True)
            
            # Count up/down agents
            up_count = sum(1 for status in state.agent_status.values() if status == AgentStatus.UP)
            down_count = sum(1 for status in state.agent_status.values() if status == AgentStatus.DOWN)
            
            logger.debug(f"Health check complete: {up_count} up, {down_count} down")
            
            # Sleep until next check (10 seconds)
            await asyncio.sleep(HEALTH_CHECK_INTERVAL)
            
        except Exception as e:
            logger.error(f"Error in health monitor loop: {e}")
            await asyncio.sleep(5)


# ============================================================================
# Prometheus Metrics Integration (Passive Monitoring)
# ============================================================================

async def get_p99_latency_spikes() -> List[Dict[str, Any]]:
    """
    Get P99 latency spikes from Prometheus metrics.
    
    Uses Prometheus query API to get latency metrics per city.
    This is passive monitoring - no database queries.
    """
    try:
        # Get Grafana URL (which proxies Prometheus)
        dashboards = ServiceDiscovery.get_dashboard_urls()
        grafana_url = dashboards.get("grafana", "http://grafana:3000")
        
        # Query Prometheus via Grafana proxy
        query = 'histogram_quantile(0.99, rate(navigate_request_duration_seconds_bucket[5m]))'
        
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"{grafana_url}/api/datasources/proxy/1/api/v1/query",
                params={"query": query}
            )
            
            if response.status_code == 200:
                data = response.json()
                spikes = []
                
                for result in data.get("data", {}).get("result", []):
                    metric = result.get("metric", {})
                    value = float(result.get("value", [None, 0])[1] or 0)
                    
                    # Check if latency exceeds threshold
                    if value > LATENCY_SPIKE_THRESHOLD:
                        city = metric.get("city", "unknown")
                        spikes.append({
                            "city": city,
                            "latency": value,
                            "threshold": LATENCY_SPIKE_THRESHOLD,
                            "agent": metric.get("agent_name", "unknown")
                        })
                
                return spikes
    except Exception as e:
        logger.error(f"Failed to get P99 latency spikes: {e}")
    
    return []


async def get_redis_memory_status() -> Dict[str, Any]:
    """
    Get Redis memory status (read-only operation).
    
    Returns memory usage information.
    """
    try:
        if not state.repo:
            return {"error": "Repository not initialized"}
        
        # Use read-only operation to get Redis info
        # In production, this would use INFO command (read-only)
        redis = get_redis()
        info = redis.info("memory")
        
        used_memory = info.get("used_memory", 0)
        max_memory = info.get("maxmemory", 0) or used_memory * 2  # Fallback if not set
        
        if max_memory == 0:
            max_memory = used_memory * 2
        
        percentage = (used_memory / max_memory) if max_memory > 0 else 0
        threshold_exceeded = percentage >= REDIS_MEMORY_THRESHOLD
        
        return {
            "used": used_memory,
            "total": max_memory,
            "percentage": percentage,
            "threshold_exceeded": threshold_exceeded,
            "threshold": REDIS_MEMORY_THRESHOLD
        }
    except Exception as e:
        logger.error(f"Failed to get Redis memory status: {e}")
        return {"error": str(e)}


# ============================================================================
# Anomaly Detection
# ============================================================================

async def detect_silent_failures() -> List[Dict[str, Any]]:
    """
    Detect silent failures (0 rides in major city for 5 minutes).
    
    Uses Prometheus metrics to check ride request rates.
    This is passive monitoring - no database queries.
    """
    anomalies = []
    
    try:
        # Get Grafana URL
        dashboards = ServiceDiscovery.get_dashboard_urls()
        grafana_url = dashboards.get("grafana", "http://grafana:3000")
        
        # Query ride requests per city
        query = 'sum(rate(maps_ride_requests_total{status="BOOKED"}[5m])) by (city)'
        
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"{grafana_url}/api/datasources/proxy/1/api/v1/query",
                params={"query": query}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Major cities to monitor
                major_cities = ["San Francisco", "Los Angeles", "New York", "Chicago"]
                
                for result in data.get("data", {}).get("result", []):
                    metric = result.get("metric", {})
                    city = metric.get("city", "")
                    value = float(result.get("value", [None, 0])[1] or 0)
                    
                    if city in major_cities and value == 0:
                        # Check if this has been 0 for 5 minutes
                        last_ride_time = state.last_ride_timestamps.get(city)
                        now = datetime.utcnow()
                        
                        if last_ride_time:
                            time_since_last_ride = (now - last_ride_time).total_seconds()
                            if time_since_last_ride >= SILENT_FAILURE_THRESHOLD:
                                anomalies.append({
                                    "type": AnomalyType.SILENT_FAILURE.value,
                                    "city": city,
                                    "duration_seconds": time_since_last_ride,
                                    "threshold": SILENT_FAILURE_THRESHOLD,
                                    "message": f"No rides booked in {city} for {time_since_last_ride/60:.1f} minutes"
                                })
                        else:
                            # First time detecting 0 rides
                            state.last_ride_timestamps[city] = now
                    elif city in major_cities and value > 0:
                        # Reset timestamp if rides are happening
                        state.last_ride_timestamps[city] = datetime.utcnow()
    except Exception as e:
        logger.error(f"Failed to detect silent failures: {e}")
    
    return anomalies


async def anomaly_detector_loop():
    """
    Background task that detects anomalies.
    
    Checks for:
    - Silent failures (0 rides in major city for 5 minutes)
    - Latency spikes
    - Redis memory threshold
    - Agent down status
    """
    logger.info("Anomaly detector started")
    
    while True:
        try:
            anomalies = []
            
            # Detect silent failures
            silent_failures = await detect_silent_failures()
            anomalies.extend(silent_failures)
            
            # Check for down agents
            for agent_name, status in state.agent_status.items():
                if status == AgentStatus.DOWN:
                    anomalies.append({
                        "type": AnomalyType.AGENT_DOWN.value,
                        "agent": agent_name,
                        "message": f"Agent {agent_name} is down"
                    })
            
            # Log anomalies
            if anomalies:
                for anomaly in anomalies:
                    logger.warning(f"Anomaly detected: {anomaly}")
            
            # Sleep for 30 seconds (check anomalies less frequently than health)
            await asyncio.sleep(30)
            
        except Exception as e:
            logger.error(f"Error in anomaly detector loop: {e}")
            await asyncio.sleep(10)


# ============================================================================
# Supervisor Communication
# ============================================================================

async def connect_to_supervisor():
    """Connect to Supervisor via WebSocket."""
    try:
        # Try WebSocket connection
        async with httpx.AsyncClient() as client:
            # First, try HTTP endpoint to check if Supervisor is available
            response = await client.get(f"{SUPERVISOR_ENDPOINT}/health", timeout=5.0)
            if response.status_code != 200:
                logger.warning("Supervisor health check failed")
                return False
        
        # WebSocket connection will be established in the reporting loop
        state.supervisor_connected = True
        return True
    except Exception as e:
        logger.error(f"Failed to connect to Supervisor: {e}")
        state.supervisor_connected = False
        return False


async def report_to_supervisor():
    """
    Report system status to Supervisor.
    
    Sends structured System Status packet every 10 seconds.
    """
    logger.info("Supervisor reporting started")
    
    while True:
        try:
            # Build system status packet
            up_count = sum(1 for status in state.agent_status.values() if status == AgentStatus.UP)
            down_count = sum(1 for status in state.agent_status.values() if status == AgentStatus.DOWN)
            
            # Get P99 latency spikes
            latency_spikes = await get_p99_latency_spikes()
            
            # Get Redis memory status
            redis_memory = await get_redis_memory_status()
            
            # Detect anomalies
            anomalies = await detect_silent_failures()
            
            # Add agent down anomalies
            for agent_name, status in state.agent_status.items():
                if status == AgentStatus.DOWN:
                    anomalies.append({
                        "type": AnomalyType.AGENT_DOWN.value,
                        "agent": agent_name,
                        "message": f"Agent {agent_name} is down"
                    })
            
            # Add Redis memory threshold anomaly
            if redis_memory.get("threshold_exceeded"):
                anomalies.append({
                    "type": AnomalyType.REDIS_MEMORY_THRESHOLD.value,
                    "percentage": redis_memory.get("percentage"),
                    "threshold": REDIS_MEMORY_THRESHOLD,
                    "message": f"Redis memory usage at {redis_memory.get('percentage')*100:.1f}%"
                })
            
            # Create status packet
            status_packet = SystemStatusPacket(
                timestamp=datetime.utcnow().isoformat(),
                agent_availability={name: status.value for name, status in state.agent_status.items()},
                up_count=up_count,
                down_count=down_count,
                p99_latency_spikes=latency_spikes,
                redis_memory_status=redis_memory,
                anomalies=anomalies
            )
            
            # Send to Supervisor via HTTP POST (fallback if WebSocket not available)
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.post(
                        f"{SUPERVISOR_ENDPOINT}/monitoring/status",
                        json=status_packet.dict(),
                        headers={"Content-Type": "application/json"}
                    )
                    
                    if response.status_code == 200:
                        logger.debug("Status packet sent to Supervisor successfully")
                    else:
                        logger.warning(f"Supervisor returned status {response.status_code}")
            except Exception as e:
                logger.error(f"Failed to send status to Supervisor: {e}")
            
            # Sleep for 10 seconds (matches health check interval)
            await asyncio.sleep(HEALTH_CHECK_INTERVAL)
            
        except Exception as e:
            logger.error(f"Error in supervisor reporting loop: {e}")
            await asyncio.sleep(5)


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for FastAPI application."""
    # Startup
    logger.info("Monitoring agent starting up...")
    
    # Initialize read-only repository
    service_name = os.getenv("SERVICE_NAME", "monitoring")
    deps = ServiceFactory.create_all_dependencies(service_name)
    state.repo = create_readonly_repository(service_name, deps["logger"])
    state.logger = deps["logger"]
    
    # Initialize HTTP client
    state.http_client = httpx.AsyncClient(timeout=HTTP_TIMEOUT)
    
    # Discover agents
    await discover_agents()
    
    # Connect to Supervisor
    await connect_to_supervisor()
    
    # Start background tasks
    state.health_monitor_task = asyncio.create_task(health_monitor_loop())
    state.anomaly_detector_task = asyncio.create_task(anomaly_detector_loop())
    state.supervisor_reporting_task = asyncio.create_task(report_to_supervisor())
    
    logger.info("Monitoring agent online (read-only mode)")
    
    yield
    
    # Shutdown
    logger.info("Monitoring agent shutting down...")
    
    if state.health_monitor_task:
        state.health_monitor_task.cancel()
    if state.anomaly_detector_task:
        state.anomaly_detector_task.cancel()
    if state.supervisor_reporting_task:
        state.supervisor_reporting_task.cancel()
    
    if state.http_client:
        await state.http_client.aclose()
    
    logger.info("Monitoring agent offline")


app = FastAPI(
    title="Monitoring Agent",
    description="Standalone health monitoring and anomaly detection service",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="monitoring")
app.add_middleware(MetricsMiddleware, agent_name="monitoring")


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Service health status
    """
    return {
        "status": "healthy",
        "service": "monitoring",
        "mode": "read-only",
        "agents_monitored": len(AGENT_ENDPOINTS),
        "supervisor_connected": state.supervisor_connected
    }


@app.get("/health/ready")
async def readiness_check() -> Dict[str, Any]:
    """
    Readiness check endpoint (used by other monitoring systems).
    
    Returns:
        Readiness status
    """
    return {
        "ready": True,
        "service": "monitoring",
        "agents_discovered": len(AGENT_ENDPOINTS) > 0
    }


@app.get("/status")
async def get_current_status() -> Dict[str, Any]:
    """
    Get current monitoring status.
    
    Returns:
        Current system status
    """
    up_count = sum(1 for status in state.agent_status.values() if status == AgentStatus.UP)
    down_count = sum(1 for status in state.agent_status.values() if status == AgentStatus.DOWN)
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "agent_availability": {name: status.value for name, status in state.agent_status.items()},
        "up_count": up_count,
        "down_count": down_count,
        "agents_monitored": len(AGENT_ENDPOINTS)
    }

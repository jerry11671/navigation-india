"""
SVP - System Vitality Protocol Agent

The SVP Agent is the central nervous system for the Titanium platform.
It provides:
1. UI Error Ingestion - Captures errors from Flutter web/mobile apps
2. Docker Health Monitoring - Detects container conflicts and auto-heals
3. Network Connectivity Diagnosis - Identifies and reports network issues
4. Agentic Self-Healing - Automatically resolves common infrastructure issues
5. Cross-Platform Error Correlation - Links UI errors to backend failures

This agent operates at Level 2100 - fully autonomous with human oversight.
"""

import asyncio
import json
import os
import re
import subprocess
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set

import httpx
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from shared.logger import logger
from shared.redis_client import get_redis


# ============================================================================
# Configuration
# ============================================================================

SVP_PORT = int(os.environ.get("SVP_PORT", "8050"))
REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD", "")

# Health check intervals
DOCKER_HEALTH_INTERVAL = 30  # seconds
SERVICE_HEALTH_INTERVAL = 10  # seconds
UI_ERROR_AGGREGATION_WINDOW = 60  # seconds

# Self-healing thresholds
CONTAINER_RESTART_THRESHOLD = 3  # consecutive failures before restart
ERROR_SPIKE_THRESHOLD = 10  # errors per minute to trigger alert
NETWORK_TIMEOUT_THRESHOLD = 5  # seconds

# Redis keys
REDIS_UI_ERRORS_KEY = "svp:ui_errors"
REDIS_DOCKER_STATE_KEY = "svp:docker_state"
REDIS_HEALING_LOG_KEY = "svp:healing_log"
REDIS_ERROR_STATS_KEY = "svp:error_stats"
REDIS_CONNECTED_CLIENTS_KEY = "svp:connected_clients"

# Known services with Docker container names and internal ports
# Format: {"service_name": {"container": "docker_container_name", "port": internal_port}}
KNOWN_SERVICES = {
    "identity-service": {"container": "identity-service", "port": 8030},
    "support-service": {"container": "support-service", "port": 8020},
    "negotiator-engine": {"container": "negotiator-engine", "port": 8000},
    "treasurer": {"container": "treasurer", "port": 8000},
    "matchmaker": {"container": "matchmaker", "port": 8000},
    "api-gateway": {"container": "api-gateway", "port": 8000},
    "architect-engine": {"container": "architect-engine", "port": 8000},
    "communications-service": {"container": "communications-service", "port": 8040},
    "archivist": {"container": "archivist", "port": 8000},
    "incubator": {"container": "incubator", "port": 8000},
    "reputation": {"container": "reputation", "port": 8000},
    "compliance-audit": {"container": "compliance-audit", "port": 8000},
    "subscription": {"container": "subscription", "port": 8000},
    "registration-driver": {"container": "registration-driver", "port": 8000},
    "registration-passenger": {"container": "registration-passenger", "port": 8000},
    "offer-management": {"container": "offer-management", "port": 8000},
    "config-server": {"container": "config-server", "port": 8000},
}


# ============================================================================
# Models
# ============================================================================

class ErrorSeverity(str, Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorSource(str, Enum):
    CUSTOMER_UI = "customer_ui"
    DRIVER_UI = "driver_ui"
    ADMIN_PANEL = "admin_panel"
    BACKEND = "backend"
    DOCKER = "docker"
    NETWORK = "network"


class UIErrorReport(BaseModel):
    """Error report from Flutter UI apps."""
    app: str = Field(..., description="App identifier: customer, driver, admin")
    error_type: str = Field(..., description="Error type: network, auth, ui, runtime")
    message: str = Field(..., description="Error message")
    stack_trace: Optional[str] = Field(None, description="Stack trace if available")
    user_id: Optional[str] = Field(None, description="User ID if authenticated")
    device_info: Optional[Dict[str, Any]] = Field(None, description="Device/browser info")
    timestamp: Optional[str] = Field(None, description="Client-side timestamp")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    severity: ErrorSeverity = Field(ErrorSeverity.ERROR, description="Error severity")


class DockerContainerState(BaseModel):
    """Docker container state."""
    container_id: str
    name: str
    status: str
    health: Optional[str] = None
    created: Optional[str] = None
    ports: Optional[str] = None  # Ports is a string from docker ps output
    error: Optional[str] = None


class HealingAction(BaseModel):
    """Self-healing action record."""
    action_id: str
    action_type: str
    target: str
    reason: str
    timestamp: str
    success: bool
    details: Optional[Dict[str, Any]] = None


class SystemVitals(BaseModel):
    """Overall system vitals."""
    timestamp: str
    docker_healthy: bool
    services_up: int
    services_down: int
    ui_errors_last_hour: int
    network_issues: int
    healing_actions_today: int
    connected_ui_clients: int


# ============================================================================
# Error Pattern Detection
# ============================================================================

class ErrorPatternDetector:
    """Detects and classifies error patterns for intelligent diagnosis."""
    
    NETWORK_PATTERNS = [
        (r"DioException.*connection error", "NETWORK_UNREACHABLE"),
        (r"XMLHttpRequest.*onError", "CORS_OR_NETWORK"),
        (r"SocketException", "SOCKET_ERROR"),
        (r"Connection refused", "SERVICE_DOWN"),
        (r"Connection timed out", "TIMEOUT"),
        (r"Failed to fetch", "FETCH_FAILED"),
        (r"net::ERR_", "BROWSER_NETWORK_ERROR"),
    ]
    
    AUTH_PATTERNS = [
        (r"401.*Unauthorized", "AUTH_EXPIRED"),
        (r"403.*Forbidden", "AUTH_FORBIDDEN"),
        (r"OTP.*failed", "OTP_FAILURE"),
        (r"Token.*expired", "TOKEN_EXPIRED"),
        (r"Invalid.*token", "INVALID_TOKEN"),
    ]
    
    DOCKER_PATTERNS = [
        (r"Conflict.*container name.*already in use", "CONTAINER_NAME_CONFLICT"),
        (r"port is already allocated", "PORT_CONFLICT"),
        (r"No such container", "CONTAINER_NOT_FOUND"),
        (r"Cannot connect to the Docker daemon", "DOCKER_DAEMON_DOWN"),
    ]
    
    @classmethod
    def classify_error(cls, message: str) -> Dict[str, Any]:
        """Classify an error message and return diagnosis info."""
        message_lower = message.lower()
        
        # Check network patterns
        for pattern, error_code in cls.NETWORK_PATTERNS:
            if re.search(pattern, message, re.IGNORECASE):
                return {
                    "category": "network",
                    "code": error_code,
                    "healable": error_code in ["SERVICE_DOWN", "TIMEOUT"],
                    "suggested_action": cls._get_network_action(error_code),
                }
        
        # Check auth patterns
        for pattern, error_code in cls.AUTH_PATTERNS:
            if re.search(pattern, message, re.IGNORECASE):
                return {
                    "category": "auth",
                    "code": error_code,
                    "healable": False,
                    "suggested_action": cls._get_auth_action(error_code),
                }
        
        # Check Docker patterns
        for pattern, error_code in cls.DOCKER_PATTERNS:
            if re.search(pattern, message, re.IGNORECASE):
                return {
                    "category": "docker",
                    "code": error_code,
                    "healable": error_code in ["CONTAINER_NAME_CONFLICT", "PORT_CONFLICT"],
                    "suggested_action": cls._get_docker_action(error_code),
                }
        
        return {
            "category": "unknown",
            "code": "UNCLASSIFIED",
            "healable": False,
            "suggested_action": "Manual investigation required",
        }
    
    @staticmethod
    def _get_network_action(code: str) -> str:
        actions = {
            "NETWORK_UNREACHABLE": "Check if backend services are running",
            "CORS_OR_NETWORK": "Verify CORS configuration and network connectivity",
            "SOCKET_ERROR": "Check service availability and firewall rules",
            "SERVICE_DOWN": "Restart the affected service container",
            "TIMEOUT": "Check service health and increase timeout if needed",
            "FETCH_FAILED": "Verify API endpoint and network connectivity",
            "BROWSER_NETWORK_ERROR": "Check browser console for detailed error",
        }
        return actions.get(code, "Investigate network issue")
    
    @staticmethod
    def _get_auth_action(code: str) -> str:
        actions = {
            "AUTH_EXPIRED": "User needs to re-authenticate",
            "AUTH_FORBIDDEN": "Check user permissions",
            "OTP_FAILURE": "Verify OTP service is running and SMS gateway is configured",
            "TOKEN_EXPIRED": "Token refresh required",
            "INVALID_TOKEN": "Clear local storage and re-authenticate",
        }
        return actions.get(code, "Investigate auth issue")
    
    @staticmethod
    def _get_docker_action(code: str) -> str:
        actions = {
            "CONTAINER_NAME_CONFLICT": "Remove or rename conflicting container",
            "PORT_CONFLICT": "Stop process using the port or use different port",
            "CONTAINER_NOT_FOUND": "Container may have been removed, recreate if needed",
            "DOCKER_DAEMON_DOWN": "Start Docker daemon",
        }
        return actions.get(code, "Investigate Docker issue")


# ============================================================================
# Self-Healing Engine
# ============================================================================

class SelfHealingEngine:
    """Autonomous self-healing capabilities for common issues."""
    
    def __init__(self):
        self.healing_history: List[HealingAction] = []
        self.redis = None
    
    async def initialize(self):
        """Initialize Redis connection."""
        try:
            self.redis = get_redis()
        except Exception as e:
            logger.warning(f"Redis not available for healing engine: {e}")
    
    async def heal_container_conflict(self, container_name: str) -> HealingAction:
        """
        Heal a Docker container name conflict by removing the old container.
        
        This is safe because:
        1. We only remove stopped/dead containers
        2. If container is running, we log and skip
        """
        action_id = f"heal_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{container_name}"
        
        try:
            # First, inspect the container
            inspect_result = subprocess.run(
                ["docker", "inspect", container_name, "--format", "{{.State.Status}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            
            if inspect_result.returncode != 0:
                # Container doesn't exist, nothing to heal
                return HealingAction(
                    action_id=action_id,
                    action_type="container_conflict_resolution",
                    target=container_name,
                    reason="Container name conflict",
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    success=True,
                    details={"message": "Container not found, conflict may be resolved"},
                )
            
            status = inspect_result.stdout.strip()
            
            if status in ["running", "restarting"]:
                # Container is running, don't remove it
                logger.warning(f"Container {container_name} is {status}, not removing")
                return HealingAction(
                    action_id=action_id,
                    action_type="container_conflict_resolution",
                    target=container_name,
                    reason="Container name conflict",
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    success=False,
                    details={"message": f"Container is {status}, manual intervention required"},
                )
            
            # Container is stopped/exited/dead, safe to remove
            remove_result = subprocess.run(
                ["docker", "rm", "-f", container_name],
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            success = remove_result.returncode == 0
            
            action = HealingAction(
                action_id=action_id,
                action_type="container_conflict_resolution",
                target=container_name,
                reason="Container name conflict - removed stale container",
                timestamp=datetime.now(timezone.utc).isoformat(),
                success=success,
                details={
                    "previous_status": status,
                    "stdout": remove_result.stdout,
                    "stderr": remove_result.stderr if not success else None,
                },
            )
            
            await self._log_healing_action(action)
            return action
            
        except subprocess.TimeoutExpired:
            return HealingAction(
                action_id=action_id,
                action_type="container_conflict_resolution",
                target=container_name,
                reason="Container name conflict",
                timestamp=datetime.now(timezone.utc).isoformat(),
                success=False,
                details={"error": "Docker command timed out"},
            )
        except Exception as e:
            return HealingAction(
                action_id=action_id,
                action_type="container_conflict_resolution",
                target=container_name,
                reason="Container name conflict",
                timestamp=datetime.now(timezone.utc).isoformat(),
                success=False,
                details={"error": str(e)},
            )
    
    async def restart_service(self, service_name: str) -> HealingAction:
        """Restart a Docker service container."""
        return await self.restart_container(service_name, reason="Service health check failed")
    
    async def restart_container(self, container_name: str, reason: str = "Container restart requested") -> HealingAction:
        """Restart a Docker container."""
        action_id = f"restart_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{container_name}"
        
        logger.info(f"🔧 Restarting container: {container_name}")
        
        try:
            result = subprocess.run(
                ["docker", "restart", container_name],
                capture_output=True,
                text=True,
                timeout=120,  # Give containers more time to restart
            )
            
            success = result.returncode == 0
            
            if success:
                # Wait a moment and verify it's running
                await asyncio.sleep(3)
                check_result = subprocess.run(
                    ["docker", "inspect", container_name, "--format", "{{.State.Status}}"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if check_result.returncode == 0:
                    container_status = check_result.stdout.strip().lower()
                    success = container_status == "running"
                    if not success:
                        logger.warning(f"Container {container_name} restarted but status is: {container_status}")
            
            action = HealingAction(
                action_id=action_id,
                action_type="container_restart",
                target=container_name,
                reason=reason,
                timestamp=datetime.now(timezone.utc).isoformat(),
                success=success,
                details={
                    "stdout": result.stdout,
                    "stderr": result.stderr if not success else None,
                },
            )
            
            await self._log_healing_action(action)
            
            if success:
                logger.info(f"✅ Container {container_name} restarted successfully")
            else:
                logger.error(f"❌ Failed to restart container {container_name}: {result.stderr}")
            
            return action
            
        except subprocess.TimeoutExpired:
            logger.error(f"⏱️ Timeout restarting container {container_name}")
            return HealingAction(
                action_id=action_id,
                action_type="container_restart",
                target=container_name,
                reason=reason,
                timestamp=datetime.now(timezone.utc).isoformat(),
                success=False,
                details={"error": "Docker restart command timed out"},
            )
        except Exception as e:
            logger.error(f"❌ Error restarting container {container_name}: {e}")
            return HealingAction(
                action_id=action_id,
                action_type="container_restart",
                target=container_name,
                reason=reason,
                timestamp=datetime.now(timezone.utc).isoformat(),
                success=False,
                details={"error": str(e)},
            )
    
    async def _log_healing_action(self, action: HealingAction):
        """Log healing action to Redis."""
        if self.redis:
            try:
                self.redis.lpush(REDIS_HEALING_LOG_KEY, action.model_dump_json())
                self.redis.ltrim(REDIS_HEALING_LOG_KEY, 0, 999)  # Keep last 1000 actions
            except Exception as e:
                logger.warning(f"Failed to log healing action to Redis: {e}")
        
        self.healing_history.append(action)
        if len(self.healing_history) > 100:
            self.healing_history = self.healing_history[-100:]


# ============================================================================
# Docker Health Monitor
# ============================================================================

class DockerHealthMonitor:
    """Monitors Docker container health and detects issues."""
    
    def __init__(self, healing_engine: SelfHealingEngine):
        self.healing_engine = healing_engine
        self.container_states: Dict[str, DockerContainerState] = {}
        self.failure_counts: Dict[str, int] = {}
    
    async def check_all_containers(self) -> List[DockerContainerState]:
        """Check health of all Titanium containers."""
        try:
            # Get all containers - we'll filter in code to catch everything
            result = subprocess.run(
                [
                    "docker", "ps", "-a",
                    "--format", "{{json .}}",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            states = []
            for line in result.stdout.strip().split("\n"):
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    state = DockerContainerState(
                        container_id=data.get("ID", ""),
                        name=data.get("Names", ""),
                        status=data.get("Status", ""),
                        health=data.get("Health", None),
                        ports=data.get("Ports", None),
                    )
                    states.append(state)
                    self.container_states[state.name] = state
                except json.JSONDecodeError:
                    continue
            
            return states
            
        except Exception as e:
            logger.error(f"Failed to check Docker containers: {e}")
            return []
    
    async def detect_conflicts(self) -> List[str]:
        """Detect container name conflicts."""
        conflicts = []
        
        try:
            # Check for containers with same name but different IDs
            result = subprocess.run(
                ["docker", "ps", "-a", "--format", "{{.Names}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            
            names = result.stdout.strip().split("\n")
            seen = set()
            for name in names:
                if name in seen:
                    conflicts.append(name)
                seen.add(name)
                
        except Exception as e:
            logger.error(f"Failed to detect conflicts: {e}")
        
        return conflicts


# ============================================================================
# Service Health Monitor with Root Cause Analysis
# ============================================================================

@dataclass
class ServiceHealthResult:
    """Detailed service health check result."""
    service_name: str
    container: str
    port: int
    healthy: bool
    response_time_ms: Optional[float] = None
    status_code: Optional[int] = None
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    root_cause: Optional[str] = None
    suggested_fix: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "service_name": self.service_name,
            "container": self.container,
            "port": self.port,
            "healthy": self.healthy,
            "response_time_ms": self.response_time_ms,
            "status_code": self.status_code,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "root_cause": self.root_cause,
            "suggested_fix": self.suggested_fix,
            "timestamp": self.timestamp,
        }


class ServiceHealthMonitor:
    """Monitors backend service health via HTTP with root cause analysis."""
    
    def __init__(self):
        self.service_states: Dict[str, bool] = {}
        self.service_details: Dict[str, ServiceHealthResult] = {}
        self.failure_history: Dict[str, List[ServiceHealthResult]] = {}
        self.consecutive_failures: Dict[str, int] = {}
        self.http_client: Optional[httpx.AsyncClient] = None
        self.cto_notifier: Optional[Any] = None
    
    async def initialize(self):
        """Initialize HTTP client."""
        self.http_client = httpx.AsyncClient(timeout=NETWORK_TIMEOUT_THRESHOLD)
    
    async def close(self):
        """Close HTTP client."""
        if self.http_client:
            await self.http_client.aclose()
    
    def set_cto_notifier(self, notifier):
        """Set the CTO notifier for service failure alerts."""
        self.cto_notifier = notifier
    
    async def check_service(self, name: str, config: Dict[str, Any]) -> ServiceHealthResult:
        """Check if a service is healthy via Docker network with detailed diagnostics."""
        container = config.get("container", name)
        port = config.get("port", 8000)
        
        result = ServiceHealthResult(
            service_name=name,
            container=container,
            port=port,
            healthy=False,
        )
        
        if not self.http_client:
            result.error_type = "CLIENT_NOT_INITIALIZED"
            result.error_message = "HTTP client not initialized"
            result.root_cause = "SVP internal error"
            return result
        
        url = f"http://{container}:{port}/health"
        start_time = asyncio.get_event_loop().time()
        
        try:
            response = await self.http_client.get(url)
            response_time = (asyncio.get_event_loop().time() - start_time) * 1000
            
            result.response_time_ms = response_time
            result.status_code = response.status_code
            
            if response.status_code == 200:
                result.healthy = True
                self.consecutive_failures[name] = 0
            else:
                result.error_type = "HTTP_ERROR"
                result.error_message = f"Service returned HTTP {response.status_code}"
                result.root_cause = self._analyze_http_error(response.status_code, response.text)
                result.suggested_fix = self._suggest_http_fix(response.status_code)
                
        except httpx.ConnectError as e:
            result.error_type = "CONNECTION_REFUSED"
            result.error_message = str(e)
            result.root_cause, result.suggested_fix = await self._analyze_connection_error(name, container, port)
            
        except httpx.TimeoutException as e:
            result.error_type = "TIMEOUT"
            result.error_message = f"Service did not respond within {NETWORK_TIMEOUT_THRESHOLD}s"
            result.root_cause = "Service is overloaded or stuck"
            result.suggested_fix = "Check service logs for blocking operations or increase resources"
            
        except Exception as e:
            result.error_type = "UNKNOWN_ERROR"
            result.error_message = str(e)
            result.root_cause = "Unexpected error during health check"
            result.suggested_fix = "Check SVP logs and service logs for details"
        
        # Update state
        self.service_states[name] = result.healthy
        self.service_details[name] = result
        
        # Track failures
        if not result.healthy:
            self.consecutive_failures[name] = self.consecutive_failures.get(name, 0) + 1
            
            # Store in failure history
            if name not in self.failure_history:
                self.failure_history[name] = []
            self.failure_history[name].append(result)
            if len(self.failure_history[name]) > 10:
                self.failure_history[name] = self.failure_history[name][-10:]
            
            # Notify CTO after 3 consecutive failures
            if self.consecutive_failures[name] == 3:
                await self._notify_cto_service_failure(result)
        
        return result
    
    def _analyze_http_error(self, status_code: int, response_text: str) -> str:
        """Analyze HTTP error and determine root cause."""
        if status_code == 500:
            return "Internal server error - likely a code bug or unhandled exception"
        elif status_code == 502:
            return "Bad gateway - upstream service is down"
        elif status_code == 503:
            return "Service unavailable - service is overloaded or in maintenance"
        elif status_code == 504:
            return "Gateway timeout - upstream service is too slow"
        elif status_code == 404:
            return "Health endpoint not found - /health route may not be implemented"
        elif status_code == 401 or status_code == 403:
            return "Authentication/authorization error on health endpoint"
        else:
            return f"Unexpected HTTP status: {status_code}"
    
    def _suggest_http_fix(self, status_code: int) -> str:
        """Suggest fix for HTTP error."""
        if status_code == 500:
            return "Check service logs for exception stack trace and fix the bug"
        elif status_code == 502 or status_code == 503:
            return "Restart the service or check its dependencies"
        elif status_code == 504:
            return "Increase timeout or optimize slow operations"
        elif status_code == 404:
            return "Add /health endpoint to the service"
        else:
            return "Check service configuration and logs"
    
    async def _analyze_connection_error(self, name: str, container: str, port: int) -> tuple:
        """Analyze connection error and determine root cause."""
        # Check if container is running
        try:
            result = subprocess.run(
                ["docker", "inspect", container, "--format", "{{.State.Status}}"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            
            if result.returncode != 0:
                return (
                    f"Container '{container}' does not exist",
                    f"Create and start the container: docker-compose up -d {name}"
                )
            
            status = result.stdout.strip()
            
            if status == "exited":
                # Get exit code
                exit_result = subprocess.run(
                    ["docker", "inspect", container, "--format", "{{.State.ExitCode}}"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                exit_code = exit_result.stdout.strip()
                return (
                    f"Container exited with code {exit_code} - likely a startup error",
                    "Check container logs: docker logs " + container
                )
            
            elif status == "restarting":
                return (
                    "Container is in restart loop - likely a code bug preventing startup",
                    "Check container logs for startup errors: docker logs " + container
                )
            
            elif status == "running":
                # Container is running but not responding - check if port is listening
                return (
                    f"Container is running but not listening on port {port}",
                    f"Verify the service is configured to listen on port {port} inside the container"
                )
            
            else:
                return (
                    f"Container is in unexpected state: {status}",
                    "Restart the container: docker restart " + container
                )
                
        except Exception as e:
            return (
                f"Could not determine container status: {e}",
                "Check Docker daemon is running and container exists"
            )
    
    async def _notify_cto_service_failure(self, result: ServiceHealthResult):
        """Notify CTO about persistent service failure."""
        logger.critical(
            f"🚨 [CTO ALERT] Service {result.service_name} failing for 3+ consecutive checks"
        )
        logger.critical(f"   📋 Error: {result.error_type} - {result.error_message}")
        logger.critical(f"   🔍 Root cause: {result.root_cause}")
        logger.critical(f"   💡 Fix: {result.suggested_fix}")
        
        if self.cto_notifier:
            notification = {
                "type": "SERVICE_FAILURE_ALERT",
                "priority": "IMMEDIATE",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "service": result.service_name,
                "container": result.container,
                "port": result.port,
                "error_type": result.error_type,
                "error_message": result.error_message,
                "root_cause": result.root_cause,
                "suggested_fix": result.suggested_fix,
                "consecutive_failures": self.consecutive_failures.get(result.service_name, 0),
                "action_required": True,
            }
            
            try:
                redis = get_redis()
                redis.publish("svp:cto_alerts", json.dumps(notification))
                redis.lpush("svp:cto_notifications", json.dumps(notification))
                redis.ltrim("svp:cto_notifications", 0, 99)
            except Exception as e:
                logger.warning(f"Failed to publish CTO notification: {e}")
    
    async def check_all_services(self) -> Dict[str, bool]:
        """Check all known services via Docker network."""
        tasks = [
            self.check_service(name, config)
            for name, config in KNOWN_SERVICES.items()
        ]
        await asyncio.gather(*tasks, return_exceptions=True)
        return self.service_states.copy()
    
    def get_service_report(self) -> Dict[str, Any]:
        """Get comprehensive service health report."""
        healthy_services = [name for name, healthy in self.service_states.items() if healthy]
        unhealthy_services = [name for name, healthy in self.service_states.items() if not healthy]
        
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_services": len(self.service_states),
            "healthy_count": len(healthy_services),
            "unhealthy_count": len(unhealthy_services),
            "healthy_services": healthy_services,
            "unhealthy_services": unhealthy_services,
            "service_details": {
                name: result.to_dict() 
                for name, result in self.service_details.items()
            },
            "consecutive_failures": self.consecutive_failures,
        }


# ============================================================================
# UI Error Aggregator
# ============================================================================

class UIErrorAggregator:
    """Aggregates and analyzes UI errors from Flutter apps."""
    
    def __init__(self):
        self.errors: List[Dict[str, Any]] = []
        self.error_counts: Dict[str, int] = {}
        self.redis = None
    
    async def initialize(self):
        """Initialize Redis connection."""
        try:
            self.redis = get_redis()
        except Exception as e:
            logger.warning(f"Redis not available for error aggregator: {e}")
    
    async def ingest_error(self, error: UIErrorReport) -> Dict[str, Any]:
        """Ingest and analyze a UI error."""
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Classify the error
        classification = ErrorPatternDetector.classify_error(error.message)
        
        error_record = {
            "id": f"ui_error_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}",
            "app": error.app,
            "error_type": error.error_type,
            "message": error.message,
            "severity": error.severity.value,
            "classification": classification,
            "user_id": error.user_id,
            "device_info": error.device_info,
            "context": error.context,
            "timestamp": timestamp,
            "client_timestamp": error.timestamp,
        }
        
        # Store in memory
        self.errors.append(error_record)
        if len(self.errors) > 1000:
            self.errors = self.errors[-1000:]
        
        # Update counts
        error_key = f"{error.app}:{classification['code']}"
        self.error_counts[error_key] = self.error_counts.get(error_key, 0) + 1
        
        # Store in Redis
        if self.redis:
            try:
                self.redis.lpush(REDIS_UI_ERRORS_KEY, json.dumps(error_record))
                self.redis.ltrim(REDIS_UI_ERRORS_KEY, 0, 9999)  # Keep last 10000 errors
                
                # Update error stats
                self.redis.hincrby(REDIS_ERROR_STATS_KEY, error_key, 1)
            except Exception as e:
                logger.warning(f"Failed to store error in Redis: {e}")
        
        # Log based on severity
        if error.severity == ErrorSeverity.CRITICAL:
            logger.critical(f"🚨 CRITICAL UI ERROR [{error.app}]: {error.message}")
        elif error.severity == ErrorSeverity.ERROR:
            logger.error(f"❌ UI ERROR [{error.app}]: {error.message}")
        elif error.severity == ErrorSeverity.WARNING:
            logger.warning(f"⚠️ UI WARNING [{error.app}]: {error.message}")
        
        return error_record
    
    def get_error_stats(self) -> Dict[str, Any]:
        """Get error statistics."""
        now = datetime.now(timezone.utc)
        hour_ago = now - timedelta(hours=1)
        
        recent_errors = [
            e for e in self.errors
            if datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")) > hour_ago
        ]
        
        by_app = {}
        by_category = {}
        by_code = {}
        
        for error in recent_errors:
            app = error["app"]
            category = error["classification"]["category"]
            code = error["classification"]["code"]
            
            by_app[app] = by_app.get(app, 0) + 1
            by_category[category] = by_category.get(category, 0) + 1
            by_code[code] = by_code.get(code, 0) + 1
        
        return {
            "total_last_hour": len(recent_errors),
            "by_app": by_app,
            "by_category": by_category,
            "by_code": by_code,
            "spike_detected": len(recent_errors) > ERROR_SPIKE_THRESHOLD * 60,
        }


# ============================================================================
# Application State
# ============================================================================

class SVPState:
    """Application state for SVP agent."""
    
    def __init__(self):
        self.healing_engine = SelfHealingEngine()
        self.docker_monitor = DockerHealthMonitor(self.healing_engine)
        self.service_monitor = ServiceHealthMonitor()
        self.error_aggregator = UIErrorAggregator()
        self.code_bug_detector: Optional[Any] = None  # Initialized in lifespan
        self.connected_clients: Set[WebSocket] = set()
        self.background_tasks: List[asyncio.Task] = []
        self.startup_diagnostics_report: Optional[Any] = None
        self.last_diagnostics_run: Optional[datetime] = None


state = SVPState()


# ============================================================================
# Background Tasks
# ============================================================================

async def docker_health_loop():
    """Background task to monitor Docker health and auto-heal failed containers."""
    logger.info("Docker health monitor started")
    check_count = 0
    
    while True:
        try:
            check_count += 1
            containers = await state.docker_monitor.check_all_containers()
            conflicts = await state.docker_monitor.detect_conflicts()
            
            # Categorize containers by status
            healthy = []
            unhealthy = []
            errored = []
            starting = []
            other = []
            
            for container in containers:
                status_lower = container.status.lower()
                if "healthy)" in status_lower and "unhealthy" not in status_lower:
                    healthy.append(container.name)
                elif "unhealthy" in status_lower:
                    unhealthy.append(container.name)
                elif "exited" in status_lower and "exited (0)" not in status_lower:
                    errored.append(container.name)
                elif "starting" in status_lower:
                    starting.append(container.name)
                elif "restarting" in status_lower:
                    errored.append(container.name)
                else:
                    other.append(container.name)
            
            # Periodic status log every 6 checks (~30 seconds)
            if check_count % 6 == 1:
                logger.info(f"📊 [SVP STATUS] Containers: {len(healthy)} healthy, {len(unhealthy)} unhealthy, {len(errored)} errored, {len(starting)} starting")
                if unhealthy:
                    logger.warning(f"📊 [SVP STATUS] Unhealthy containers: {', '.join(unhealthy)}")
                if errored:
                    logger.error(f"📊 [SVP STATUS] Errored containers: {', '.join(errored)}")
            
            # Auto-heal container conflicts
            for conflict_name in conflicts:
                logger.warning(f"🔍 [SVP DETECTED] Container conflict: {conflict_name}")
                logger.info(f"🔧 [SVP ACTION] Attempting to heal container conflict: {conflict_name}")
                action = await state.healing_engine.heal_container_conflict(conflict_name)
                if action.success:
                    logger.info(f"✅ [SVP HEALED] Container conflict resolved: {conflict_name}")
                else:
                    logger.error(f"❌ [SVP FAILED] Could not heal container conflict: {conflict_name}")
            
            # Check for unhealthy or errored containers and auto-heal
            for container in containers:
                status_lower = container.status.lower()
                
                if "unhealthy" in status_lower:
                    # Track failures and restart if threshold exceeded
                    state.docker_monitor.failure_counts[container.name] = \
                        state.docker_monitor.failure_counts.get(container.name, 0) + 1
                    
                    failure_count = state.docker_monitor.failure_counts[container.name]
                    
                    if failure_count >= CONTAINER_RESTART_THRESHOLD:
                        logger.warning(f"🔍 [SVP DETECTED] Container {container.name} unhealthy for {failure_count} checks")
                        logger.info(f"🔧 [SVP ACTION] Restarting unhealthy container: {container.name}")
                        action = await state.healing_engine.restart_container(container.name)
                        if action.success:
                            logger.info(f"✅ [SVP HEALED] Container {container.name} restarted successfully")
                            state.docker_monitor.failure_counts[container.name] = 0
                        else:
                            logger.error(f"❌ [SVP FAILED] Could not restart container: {container.name}")
                
                elif "exited" in status_lower and "exited (0)" not in status_lower:
                    # Container exited with error - auto-restart immediately
                    logger.warning(f"🔍 [SVP DETECTED] Container exited with error: {container.name} (status: {container.status})")
                    logger.info(f"🔧 [SVP ACTION] Restarting errored container: {container.name}")
                    action = await state.healing_engine.restart_container(container.name)
                    if action.success:
                        logger.info(f"✅ [SVP HEALED] Container {container.name} restarted successfully")
                    else:
                        logger.error(f"❌ [SVP FAILED] Could not restart container: {container.name} - {action.details}")
                
                elif "restarting" in status_lower:
                    # Container stuck in restart loop
                    logger.warning(f"🔍 [SVP DETECTED] Container stuck in restart loop: {container.name}")
                
                elif "dead" in status_lower:
                    # Dead container - try to restart
                    logger.warning(f"🔍 [SVP DETECTED] Dead container: {container.name}")
                    logger.info(f"🔧 [SVP ACTION] Attempting to revive dead container: {container.name}")
                    action = await state.healing_engine.restart_container(container.name)
                    if action.success:
                        logger.info(f"✅ [SVP HEALED] Dead container {container.name} revived")
                    else:
                        logger.error(f"❌ [SVP FAILED] Could not revive dead container: {container.name}")
            
            await asyncio.sleep(DOCKER_HEALTH_INTERVAL)
            
        except Exception as e:
            logger.error(f"❌ [SVP ERROR] Docker health loop error: {e}")
            await asyncio.sleep(10)


async def service_health_loop():
    """Background task to monitor service health with root cause analysis."""
    logger.info("Service health monitor started - monitoring endpoints with root cause analysis")
    check_count = 0
    
    while True:
        try:
            check_count += 1
            states = await state.service_monitor.check_all_services()
            
            up_count = sum(1 for v in states.values() if v)
            down_count = sum(1 for v in states.values() if not v)
            
            # Periodic status log every 3 checks (~30 seconds)
            if check_count % 3 == 1:
                logger.info(f"📊 [SVP SERVICE STATUS] Services: {up_count} up, {down_count} down")
                
                # Log healthy services with response times
                for name, result in state.service_monitor.service_details.items():
                    if result.healthy:
                        logger.info(
                            f"   ✅ {name}: listening on {result.container}:{result.port} "
                            f"(response: {result.response_time_ms:.0f}ms)"
                        )
            
            if down_count > 0:
                down_services = [k for k, v in states.items() if not v]
                
                # Log detailed diagnostics for failing services
                if check_count % 3 == 1:
                    logger.warning(f"🔍 [SVP DETECTED] Services not responding: {', '.join(down_services)}")
                    
                    # Log root cause for each failing service
                    for name in down_services:
                        result = state.service_monitor.service_details.get(name)
                        if result:
                            consecutive = state.service_monitor.consecutive_failures.get(name, 0)
                            logger.warning(
                                f"   ❌ {name}: {result.error_type} on {result.container}:{result.port} "
                                f"(failures: {consecutive})"
                            )
                            logger.warning(f"      🔍 Root cause: {result.root_cause}")
                            logger.warning(f"      💡 Fix: {result.suggested_fix}")
                
                # AUTO-REPAIR: Restart services with 3+ consecutive failures
                for name in down_services:
                    consecutive = state.service_monitor.consecutive_failures.get(name, 0)
                    if consecutive >= 3:
                        logger.info(f"🔧 [SVP AUTO-REPAIR] Restarting service {name} after {consecutive} failures")
                        action = await state.healing_engine.restart_service(name)
                        if action.success:
                            logger.info(f"✅ [SVP AUTO-REPAIR] Service {name} restarted successfully")
                            state.service_monitor.consecutive_failures[name] = 0
                        else:
                            logger.error(f"❌ [SVP AUTO-REPAIR] Failed to restart {name}: {action.details}")
            
            await asyncio.sleep(SERVICE_HEALTH_INTERVAL)
            
        except Exception as e:
            logger.error(f"❌ [SVP ERROR] Service health loop error: {e}")
            await asyncio.sleep(10)


async def broadcast_vitals():
    """Broadcast system vitals to connected WebSocket clients."""
    while True:
        try:
            if state.connected_clients:
                vitals = await get_system_vitals()
                message = json.dumps({"type": "vitals", "data": vitals.model_dump()})
                
                disconnected = set()
                for client in state.connected_clients:
                    try:
                        await client.send_text(message)
                    except Exception:
                        disconnected.add(client)
                
                state.connected_clients -= disconnected
            
            await asyncio.sleep(5)
            
        except Exception as e:
            logger.error(f"Error broadcasting vitals: {e}")
            await asyncio.sleep(5)


async def predictive_monitoring_loop():
    """
    Level 2100: Predictive failure detection loop.
    
    Monitors container metrics and predicts failures before they happen:
    - Memory leaks (predict OOM before crash)
    - CPU saturation (predict slowdown)
    - Disk full (predict before writes fail)
    - Error rate spikes (predict service degradation)
    """
    logger.info("🔮 [LEVEL 2100] Predictive monitoring started")
    
    # Wait for system to stabilize
    await asyncio.sleep(60)
    
    while True:
        try:
            if hasattr(state, 'level_2100_engine') and state.level_2100_engine:
                # Get all running containers
                containers = list(state.docker_monitor.container_states.keys())
                
                # Run predictive analysis
                predictions = await state.level_2100_engine.run_predictive_scan(containers)
                
                # Take proactive action on high-confidence predictions
                for prediction in predictions:
                    if prediction.confidence > 0.8:
                        logger.critical(
                            f"🔮 [PREDICTION] {prediction.prediction_type.value} imminent for "
                            f"{prediction.container} in {prediction.time_to_failure_seconds}s"
                        )
                        logger.critical(f"   📊 Current: {prediction.current_value:.1f}%, Threshold: {prediction.threshold}%")
                        logger.critical(f"   💡 Action: {prediction.recommended_action}")
                        
                        # Proactive healing for memory leaks
                        if prediction.prediction_type.value == "memory_leak":
                            if prediction.time_to_failure_seconds < 300:  # Less than 5 min
                                logger.warning(f"🔧 [PROACTIVE] Restarting {prediction.container} to prevent OOM")
                                await state.healing_engine.restart_container(prediction.container)
            
            await asyncio.sleep(30)  # Check every 30 seconds
            
        except Exception as e:
            logger.error(f"❌ [PREDICTION] Error in predictive monitoring: {e}")
            await asyncio.sleep(60)


async def continuous_diagnostics_loop():
    """
    Background task that runs periodic diagnostics.
    
    Runs every 5 minutes to detect:
    - Performance degradation
    - New service failures
    - Data consistency issues
    - Memory/resource leaks
    """
    logger.info("Continuous diagnostics monitor started (5-minute interval)")
    
    # Wait 5 minutes before first run (startup diagnostics already ran)
    await asyncio.sleep(300)
    
    while True:
        try:
            from agents.svp.startup_diagnostics import run_startup_diagnostics
            from agents.svp.performance_monitor import get_performance_monitor
            
            logger.info("🔄 Running periodic diagnostics...")
            
            # Run diagnostics
            report = await run_startup_diagnostics()
            state.startup_diagnostics_report = report
            state.last_diagnostics_run = datetime.now(timezone.utc)
            
            # Check for new failures
            if not report.system_ready:
                logger.warning(f"⚠️ Periodic check found issues: {report.critical_failures}")
            
            # Check performance degradation
            perf_monitor = get_performance_monitor()
            degraded = perf_monitor.get_degraded_metrics()
            if degraded:
                logger.warning(f"⚠️ Performance degradation detected: {[d['metric_type'] for d in degraded]}")
            
            await asyncio.sleep(300)  # 5 minutes
            
        except Exception as e:
            logger.error(f"Error in continuous diagnostics: {e}")
            await asyncio.sleep(60)


# ============================================================================
# Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("🚀 SVP Agent starting...")
    
    # Initialize components
    await state.healing_engine.initialize()
    await state.service_monitor.initialize()
    await state.error_aggregator.initialize()
    
    # Initialize code bug detector for realtime CTO notifications
    from agents.svp.code_bug_detector import get_code_bug_detector, code_bug_scan_loop
    state.code_bug_detector = get_code_bug_detector()
    await state.code_bug_detector.initialize()
    
    # Initialize Level 2100 Agentic Engine
    from agents.svp.level_2100_engine import get_level_2100_engine
    state.level_2100_engine = await get_level_2100_engine()
    logger.info("🚀 [LEVEL 2100] Agentic Engine activated")
    
    # Run startup diagnostics IMMEDIATELY
    logger.info("=" * 60)
    logger.info("🔍 RUNNING STARTUP DIAGNOSTICS - Level 2100 System Check")
    logger.info("=" * 60)
    
    from agents.svp.startup_diagnostics import run_startup_diagnostics
    startup_report = await run_startup_diagnostics()
    state.startup_diagnostics_report = startup_report
    
    if startup_report.system_ready:
        logger.info("✅ System is READY - All critical checks passed")
    else:
        logger.critical(f"❌ System has CRITICAL FAILURES: {startup_report.critical_failures}")
        logger.critical("⚠️ Some features may not work correctly!")
    
    logger.info("=" * 60)
    
    # Start background tasks
    state.background_tasks = [
        asyncio.create_task(docker_health_loop()),
        asyncio.create_task(service_health_loop()),
        asyncio.create_task(broadcast_vitals()),
        asyncio.create_task(continuous_diagnostics_loop()),
        asyncio.create_task(code_bug_scan_loop()),  # Scan for code bugs in containers
        asyncio.create_task(predictive_monitoring_loop()),  # Level 2100: Predict failures
    ]
    
    logger.info("✅ SVP Agent ready - System Vitality Protocol active")
    
    yield
    
    # Cleanup
    for task in state.background_tasks:
        task.cancel()
    
    await state.service_monitor.close()
    
    logger.info("SVP Agent shutdown complete")


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="SVP - System Vitality Protocol",
    description="Agentic monitoring and self-healing for Titanium platform",
    version="2100.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Helper Functions
# ============================================================================

async def get_system_vitals() -> SystemVitals:
    """Get current system vitals."""
    service_states = state.service_monitor.service_states
    error_stats = state.error_aggregator.get_error_stats()
    
    return SystemVitals(
        timestamp=datetime.now(timezone.utc).isoformat(),
        docker_healthy=all(
            "unhealthy" not in c.status.lower()
            for c in state.docker_monitor.container_states.values()
        ),
        services_up=sum(1 for v in service_states.values() if v),
        services_down=sum(1 for v in service_states.values() if not v),
        ui_errors_last_hour=error_stats["total_last_hour"],
        network_issues=error_stats["by_category"].get("network", 0),
        healing_actions_today=len(state.healing_engine.healing_history),
        connected_ui_clients=len(state.connected_clients),
    )


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "svp",
        "version": "2100.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/vitals", response_model=SystemVitals)
async def get_vitals():
    """Get current system vitals."""
    return await get_system_vitals()


@app.post("/ui/error")
async def report_ui_error(error: UIErrorReport):
    """
    Ingest a UI error from Flutter apps.
    
    This endpoint should be called by Flutter apps when errors occur.
    The SVP agent will:
    1. Classify the error
    2. Correlate with backend issues
    3. Trigger self-healing if applicable
    4. Alert admins for critical issues
    """
    record = await state.error_aggregator.ingest_error(error)
    
    # Check if this is a healable error
    classification = record["classification"]
    healing_result = None
    
    if classification["healable"]:
        if classification["code"] == "SERVICE_DOWN":
            # Try to identify which service is down from the error context
            if error.context and "endpoint" in error.context:
                endpoint = error.context["endpoint"]
                for service_name, port in KNOWN_SERVICES.items():
                    if f":{port}" in endpoint or service_name in endpoint:
                        healing_result = await state.healing_engine.restart_service(service_name)
                        break
    
    return {
        "status": "received",
        "error_id": record["id"],
        "classification": classification,
        "healing_attempted": healing_result is not None,
        "healing_result": healing_result.model_dump() if healing_result else None,
    }


@app.get("/ui/errors")
async def get_ui_errors(
    app: Optional[str] = None,
    severity: Optional[ErrorSeverity] = None,
    limit: int = 100,
):
    """Get recent UI errors with optional filtering."""
    errors = state.error_aggregator.errors[-limit:]
    
    if app:
        errors = [e for e in errors if e["app"] == app]
    
    if severity:
        errors = [e for e in errors if e["severity"] == severity.value]
    
    return {
        "count": len(errors),
        "errors": errors,
        "stats": state.error_aggregator.get_error_stats(),
    }


@app.get("/services/report")
async def get_services_report():
    """
    Get comprehensive service health report with root cause analysis.
    
    Returns detailed information about each service including:
    - Whether it's listening on the correct endpoint
    - Response times
    - Error types and root causes for failing services
    - Suggested fixes
    - Consecutive failure counts
    """
    return state.service_monitor.get_service_report()


@app.get("/services/{service_name}/diagnostics")
async def get_service_diagnostics(service_name: str):
    """
    Get detailed diagnostics for a specific service.
    
    Includes root cause analysis and suggested fixes.
    """
    if service_name not in KNOWN_SERVICES:
        raise HTTPException(status_code=404, detail=f"Service {service_name} not found")
    
    # Force a fresh check
    config = KNOWN_SERVICES[service_name]
    result = await state.service_monitor.check_service(service_name, config)
    
    return {
        "service": service_name,
        "diagnostics": result.to_dict(),
        "failure_history": [
            r.to_dict() for r in state.service_monitor.failure_history.get(service_name, [])
        ],
    }


class FlutterCodeBugReport(BaseModel):
    """Code bug report from Flutter apps."""
    app: str = Field(..., description="App name: customer, driver, admin")
    error_message: str = Field(..., description="Error message")
    stack_trace: Optional[str] = Field(None, description="Full stack trace")
    file_path: Optional[str] = Field(None, description="Dart file path")
    line_number: Optional[int] = Field(None, description="Line number")
    error_type: Optional[str] = Field(None, description="Error type classification")
    user_id: Optional[str] = Field(None, description="User ID if authenticated")
    device_info: Optional[Dict[str, Any]] = Field(None, description="Device info")


@app.post("/ui/code-bug")
async def report_flutter_code_bug(report: FlutterCodeBugReport):
    """
    Receive code-level bug reports from Flutter apps (customer-ui, driver-ui).
    
    This endpoint is for reporting actual code bugs like:
    - Null pointer exceptions
    - Type errors
    - Missing imports
    - Widget build errors
    - Riverpod provider errors
    
    These are immediately escalated to CTO for rectification.
    """
    if not state.code_bug_detector:
        return {"status": "error", "message": "Code bug detector not initialized"}
    
    bug = await state.code_bug_detector.ingest_flutter_error(
        app_name=report.app,
        error_message=report.error_message,
        stack_trace=report.stack_trace,
        file_path=report.file_path,
        line_number=report.line_number,
    )
    
    if bug:
        return {
            "status": "detected",
            "bug_id": bug.bug_id,
            "category": bug.category.value,
            "severity": bug.severity.value,
            "suggested_fix": bug.suggested_fix,
            "cto_notified": bug.notified,
        }
    
    return {
        "status": "received",
        "message": "Error logged but not classified as a code bug",
    }


@app.get("/code-bugs")
async def get_code_bugs(
    container: Optional[str] = None,
    app: Optional[str] = None,
    resolved: Optional[bool] = None,
    limit: int = 50,
):
    """Get detected code bugs with optional filtering."""
    if not state.code_bug_detector:
        return {"status": "error", "message": "Code bug detector not initialized"}
    
    bugs = list(state.code_bug_detector.detected_bugs.values())
    
    # Filter by container
    if container:
        bugs = [b for b in bugs if b.container == container]
    
    # Filter by Flutter app
    if app:
        bugs = [b for b in bugs if b.container == f"flutter:{app}"]
    
    # Filter by resolved status
    if resolved is not None:
        bugs = [b for b in bugs if b.resolved == resolved]
    
    # Sort by detection time (newest first) and limit
    bugs = sorted(bugs, key=lambda b: b.detected_at, reverse=True)[:limit]
    
    return {
        "count": len(bugs),
        "bugs": [b.to_dict() for b in bugs],
        "summary": {
            "total": len(state.code_bug_detector.detected_bugs),
            "unresolved": len(state.code_bug_detector.get_unresolved_bugs()),
            "flutter_bugs": len(state.code_bug_detector.get_flutter_bugs()),
            "by_container": state.code_bug_detector.container_bug_counts,
        },
    }


@app.post("/code-bugs/{bug_id}/resolve")
async def resolve_code_bug(bug_id: str):
    """Mark a code bug as resolved."""
    if not state.code_bug_detector:
        return {"status": "error", "message": "Code bug detector not initialized"}
    
    success = state.code_bug_detector.mark_resolved(bug_id)
    
    if success:
        return {"status": "resolved", "bug_id": bug_id}
    
    return {"status": "error", "message": f"Bug {bug_id} not found"}


@app.get("/cto/alerts")
async def get_cto_alerts(limit: int = 50):
    """Get recent CTO alerts for code bugs."""
    if not state.code_bug_detector or not state.code_bug_detector.cto_notifier:
        return {"status": "error", "message": "CTO notifier not initialized"}
    
    notifications = state.code_bug_detector.cto_notifier.get_pending_notifications()
    
    return {
        "count": len(notifications),
        "alerts": notifications[-limit:],
    }


# ============================================================================
# Level 2100 Agentic Endpoints
# ============================================================================

@app.get("/level2100/predictions")
async def get_predictions():
    """
    Get current failure predictions from Level 2100 engine.
    
    Returns predicted failures before they happen:
    - Memory leaks approaching OOM
    - CPU saturation
    - Disk space exhaustion
    - Error rate spikes
    """
    if not hasattr(state, 'level_2100_engine') or not state.level_2100_engine:
        return {"status": "error", "message": "Level 2100 engine not initialized"}
    
    predictions = state.level_2100_engine.predictive_monitor.predictions
    
    return {
        "count": len(predictions),
        "predictions": [
            {
                "type": p.prediction_type.value,
                "container": p.container,
                "confidence": p.confidence,
                "time_to_failure_seconds": p.time_to_failure_seconds,
                "current_value": p.current_value,
                "threshold": p.threshold,
                "trend": p.trend,
                "recommended_action": p.recommended_action,
                "timestamp": p.timestamp,
            }
            for p in predictions
        ],
    }


@app.get("/level2100/fix-memory")
async def get_fix_memory():
    """
    Get the fix memory - learned patterns from past fixes.
    
    Shows which fixes have worked and their success rates.
    """
    if not hasattr(state, 'level_2100_engine') or not state.level_2100_engine:
        return {"status": "error", "message": "Level 2100 engine not initialized"}
    
    fixes = state.level_2100_engine.fix_memory.fixes
    
    return {
        "total_patterns": len(fixes),
        "fixes": [
            {
                "fingerprint": f.error_fingerprint,
                "fix_type": f.fix_type,
                "container": f.container,
                "success_count": f.success_count,
                "failure_count": f.failure_count,
                "success_rate": f.success_rate,
                "applied_at": f.applied_at,
            }
            for f in fixes.values()
        ],
    }


@app.get("/level2100/dependencies")
async def get_service_dependencies():
    """
    Get the service dependency graph.
    
    Shows which services depend on which, and criticality scores.
    """
    if not hasattr(state, 'level_2100_engine') or not state.level_2100_engine:
        return {"status": "error", "message": "Level 2100 engine not initialized"}
    
    deps = state.level_2100_engine.dependency_resolver.dependencies
    
    return {
        "services": [
            {
                "service": d.service,
                "depends_on": d.depends_on,
                "depended_by": d.depended_by,
                "criticality": d.criticality,
            }
            for d in deps.values()
        ],
    }


@app.get("/level2100/fix-order")
async def get_fix_order(services: str):
    """
    Get the optimal order to fix multiple services.
    
    Takes a comma-separated list of services and returns the order
    to fix them based on dependencies.
    """
    if not hasattr(state, 'level_2100_engine') or not state.level_2100_engine:
        return {"status": "error", "message": "Level 2100 engine not initialized"}
    
    service_list = [s.strip() for s in services.split(",")]
    order = state.level_2100_engine.get_fix_order(service_list)
    
    return {
        "input": service_list,
        "fix_order": order,
    }


@app.get("/level2100/affected/{service}")
async def get_affected_services(service: str):
    """
    Get all services that would be affected if this service fails.
    
    Useful for understanding blast radius of a failure.
    """
    if not hasattr(state, 'level_2100_engine') or not state.level_2100_engine:
        return {"status": "error", "message": "Level 2100 engine not initialized"}
    
    affected = state.level_2100_engine.get_affected_services(service)
    
    return {
        "service": service,
        "affected_services": affected,
        "blast_radius": len(affected),
    }


@app.get("/level2100/status")
async def get_level_2100_status():
    """
    Get overall Level 2100 engine status.
    
    Shows all autonomous capabilities and their current state.
    """
    if not hasattr(state, 'level_2100_engine') or not state.level_2100_engine:
        return {"status": "error", "message": "Level 2100 engine not initialized"}
    
    engine = state.level_2100_engine
    
    return {
        "status": "active",
        "capabilities": {
            "predictive_monitoring": {
                "enabled": True,
                "predictions_count": len(engine.predictive_monitor.predictions),
                "metrics_tracked": len(engine.predictive_monitor.metric_history),
            },
            "fix_memory": {
                "enabled": True,
                "patterns_learned": len(engine.fix_memory.fixes),
            },
            "dependency_resolution": {
                "enabled": True,
                "services_mapped": len(engine.dependency_resolver.dependencies),
            },
            "post_fix_validation": {
                "enabled": True,
            },
            "automatic_rollback": {
                "enabled": True,
                "backups_stored": sum(len(b) for b in engine.rollback_manager.backups.values()),
            },
        },
    }


# ============================================================================
# Level 2100 System Readiness Gate - Async Event-Driven Architecture
# ============================================================================

from agents.svp.startup_orchestrator import StartupOrchestrator, get_orchestrator, ServiceState


@app.get("/system/ready")
async def check_system_ready():
    """
    Level 2100 System readiness check for Flutter apps.
    
    Uses service monitor state for fast, non-blocking response.
    """
    # Use service monitor directly for fast response (no Redis blocking)
    CRITICAL_SERVICES = ["identity-service", "negotiator-engine", "treasurer", "matchmaker"]
    OPTIONAL_SERVICES = ["support-service", "archivist", "reputation", "communications-service"]
    
    critical_status = {}
    for service in CRITICAL_SERVICES:
        is_up = state.service_monitor.service_states.get(service, False)
        critical_status[service] = is_up
    
    optional_status = {}
    for service in OPTIONAL_SERVICES:
        is_up = state.service_monitor.service_states.get(service, False)
        optional_status[service] = is_up
    
    all_critical_up = all(critical_status.values())
    total = len(CRITICAL_SERVICES) + len(OPTIONAL_SERVICES)
    up_count = sum(1 for v in critical_status.values() if v) + sum(1 for v in optional_status.values() if v)
    health_percent = int((up_count / total) * 100) if total > 0 else 0
    
    return {
        "ready": all_critical_up,
        "health_percent": health_percent,
        "critical_services": critical_status,
        "optional_services": optional_status,
        "message": "System ready" if all_critical_up else f"Waiting for: {', '.join(k for k, v in critical_status.items() if not v)}",
    }


async def _legacy_system_ready_check():
    """Fallback to polling-based check if orchestrator unavailable."""
    CRITICAL_SERVICES = ["identity-service", "negotiator-engine", "treasurer", "matchmaker"]
    OPTIONAL_SERVICES = ["support-service", "archivist", "reputation", "communications-service"]
    
    critical_status = {}
    for service in CRITICAL_SERVICES:
        is_up = state.service_monitor.service_states.get(service, False)
        critical_status[service] = is_up
    
    optional_status = {}
    for service in OPTIONAL_SERVICES:
        is_up = state.service_monitor.service_states.get(service, False)
        optional_status[service] = is_up
    
    all_critical_up = all(critical_status.values())
    total = len(CRITICAL_SERVICES) + len(OPTIONAL_SERVICES)
    up_count = sum(1 for v in critical_status.values() if v) + sum(1 for v in optional_status.values() if v)
    
    return {
        "ready": all_critical_up,
        "health_percent": int((up_count / total) * 100) if total > 0 else 0,
        "critical_services": critical_status,
        "optional_services": optional_status,
        "message": "System ready" if all_critical_up else f"Waiting for: {', '.join(k for k, v in critical_status.items() if not v)}",
    }


@app.get("/system/wait-ready")
async def wait_for_system_ready():
    """
    Level 2100 Async wait for system to become ready.
    
    Uses event-driven architecture - NO TIMEOUT.
    Waits indefinitely until all critical services are ready.
    This is the proper Level 2100 approach - async event listening.
    """
    try:
        orchestrator = await get_orchestrator()
        
        # Async wait - no polling, no timeout
        await orchestrator.wait_for_system_ready()
        
        return {
            "ready": True,
            "message": "All critical services are up",
            "correlation_id": orchestrator.correlation_id,
        }
    except Exception as e:
        logger.error(f"Wait for system ready failed: {e}")
        return {
            "ready": False,
            "message": f"Error waiting for system: {str(e)}",
        }


@app.get("/system/orchestrator/status")
async def get_orchestrator_status():
    """
    Get full orchestrator status including all services, events, and dependency graph.
    """
    try:
        orchestrator = await get_orchestrator()
        return orchestrator.get_status()
    except Exception as e:
        logger.error(f"Orchestrator status failed: {e}")
        return {"error": str(e)}


@app.get("/system/orchestrator/events")
async def get_orchestrator_events(limit: int = 50):
    """
    Get recent startup events for accountability audit.
    """
    try:
        orchestrator = await get_orchestrator()
        events = orchestrator.startup_events[-limit:]
        return {
            "count": len(events),
            "correlation_id": orchestrator.correlation_id,
            "events": [e.to_dict() for e in events],
        }
    except Exception as e:
        logger.error(f"Orchestrator events failed: {e}")
        return {"error": str(e)}


@app.post("/system/orchestrator/announce/{service_name}")
async def announce_service_ready(service_name: str):
    """
    Manually announce a service as ready (for testing/debugging).
    """
    try:
        orchestrator = await get_orchestrator()
        await orchestrator.announce_ready(service_name)
        return {"success": True, "service": service_name}
    except Exception as e:
        logger.error(f"Announce service failed: {e}")
        return {"error": str(e)}


@app.get("/docker/status")
async def get_docker_status():
    """Get Docker container status."""
    containers = await state.docker_monitor.check_all_containers()
    conflicts = await state.docker_monitor.detect_conflicts()
    
    return {
        "containers": [c.model_dump() for c in containers],
        "conflicts": conflicts,
        "total": len(containers),
        "healthy": sum(1 for c in containers if "unhealthy" not in c.status.lower()),
    }


@app.post("/docker/heal/{container_name}")
async def heal_container(container_name: str):
    """Manually trigger container healing."""
    action = await state.healing_engine.heal_container_conflict(container_name)
    return action.model_dump()


@app.get("/services/status")
async def get_services_status():
    """Get backend service status."""
    states = await state.service_monitor.check_all_services()
    return {
        "services": states,
        "up": sum(1 for v in states.values() if v),
        "down": sum(1 for v in states.values() if not v),
    }


@app.get("/healing/history")
async def get_healing_history(limit: int = 50):
    """Get healing action history."""
    history = state.healing_engine.healing_history[-limit:]
    return {
        "count": len(history),
        "actions": [a.model_dump() for a in history],
    }


@app.post("/diagnose")
async def diagnose_error(message: str):
    """Diagnose an error message and get suggested actions."""
    classification = ErrorPatternDetector.classify_error(message)
    return {
        "message": message,
        "diagnosis": classification,
    }


@app.get("/diagnostics/startup")
async def get_startup_diagnostics():
    """Get the startup diagnostics report."""
    if state.startup_diagnostics_report:
        return state.startup_diagnostics_report.to_dict()
    return {"status": "not_run", "message": "Startup diagnostics have not been run yet"}


@app.post("/diagnostics/run")
async def run_diagnostics_now():
    """Manually trigger a full diagnostics run."""
    from agents.svp.startup_diagnostics import run_startup_diagnostics
    
    report = await run_startup_diagnostics()
    state.startup_diagnostics_report = report
    state.last_diagnostics_run = datetime.now(timezone.utc)
    
    return report.to_dict()


@app.get("/performance/stats")
async def get_performance_stats(metric_type: Optional[str] = None):
    """Get performance statistics."""
    from agents.svp.performance_monitor import get_performance_monitor, PerformanceMetricType
    
    monitor = get_performance_monitor()
    
    if metric_type:
        try:
            mt = PerformanceMetricType(metric_type)
            return monitor.get_stats(mt)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid metric type: {metric_type}")
    
    return monitor.get_stats()


@app.get("/performance/alerts")
async def get_performance_alerts(limit: int = 50):
    """Get recent performance alerts."""
    from agents.svp.performance_monitor import get_performance_monitor
    
    monitor = get_performance_monitor()
    return {
        "alerts": monitor.get_recent_alerts(limit),
        "degraded_metrics": monitor.get_degraded_metrics(),
    }


@app.post("/performance/metric")
async def record_performance_metric_endpoint(
    metric_type: str,
    value: float,
    source: str,
    unit: str = "ms",
    endpoint: Optional[str] = None,
):
    """
    Record a performance metric from UI apps.
    
    This endpoint allows Flutter apps to report:
    - UI load times
    - Font loading times
    - Asset loading times
    - Frame render times
    - API response times (client-side measured)
    """
    from agents.svp.performance_monitor import record_performance_metric, PerformanceMetricType
    
    try:
        mt = PerformanceMetricType(metric_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid metric type: {metric_type}")
    
    alert = record_performance_metric(
        metric_type=mt,
        value=value,
        source=source,
        unit=unit,
        endpoint=endpoint,
    )
    
    return {
        "status": "recorded",
        "metric_type": metric_type,
        "value": value,
        "alert": alert.to_dict() if alert else None,
    }


@app.get("/system/ready")
async def check_system_ready():
    """
    Quick check if system is ready for users.
    
    Returns true only if all critical services are healthy.
    """
    if state.startup_diagnostics_report:
        return {
            "ready": state.startup_diagnostics_report.system_ready,
            "critical_failures": state.startup_diagnostics_report.critical_failures,
            "last_check": state.startup_diagnostics_report.timestamp,
        }
    
    # Run quick service check
    states = await state.service_monitor.check_all_services()
    critical_down = [
        name for name, healthy in states.items()
        if not healthy and name in ["identity-service", "gateway", "negotiator-engine", "treasurer"]
    ]
    
    return {
        "ready": len(critical_down) == 0,
        "critical_failures": critical_down,
        "last_check": datetime.now(timezone.utc).isoformat(),
    }


@app.websocket("/ws/vitals")
async def websocket_vitals(websocket: WebSocket):
    """WebSocket endpoint for real-time vitals streaming."""
    await websocket.accept()
    state.connected_clients.add(websocket)
    
    try:
        while True:
            # Keep connection alive and receive any client messages
            data = await websocket.receive_text()
            
            if data == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
            elif data == "vitals":
                vitals = await get_system_vitals()
                await websocket.send_text(json.dumps({
                    "type": "vitals",
                    "data": vitals.model_dump(),
                }))
                
    except WebSocketDisconnect:
        state.connected_clients.discard(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        state.connected_clients.discard(websocket)


@app.get("/system/full-status")
async def get_full_system_status():
    """
    Comprehensive system status with NO BLIND SPOTS.
    
    Returns complete visibility into:
    - All Docker containers and their states
    - All backend services health
    - UI error statistics
    - Performance metrics
    - Healing history
    - Critical failures
    """
    # Get Docker container status
    containers = await state.docker_monitor.check_all_containers()
    conflicts = await state.docker_monitor.detect_conflicts()
    
    # Categorize containers
    container_summary = {
        "healthy": [],
        "unhealthy": [],
        "errored": [],
        "starting": [],
        "stopped": [],
        "restarting": [],
    }
    
    for c in containers:
        status = c.status.lower()
        if "healthy)" in status and "unhealthy" not in status:
            container_summary["healthy"].append(c.name)
        elif "unhealthy" in status:
            container_summary["unhealthy"].append(c.name)
        elif "exited" in status and "exited (0)" not in status:
            container_summary["errored"].append(c.name)
        elif "starting" in status:
            container_summary["starting"].append(c.name)
        elif "exited (0)" in status or "created" in status:
            container_summary["stopped"].append(c.name)
        elif "restarting" in status:
            container_summary["restarting"].append(c.name)
    
    # Get service health
    service_states = await state.service_monitor.check_all_services()
    services_up = [name for name, healthy in service_states.items() if healthy]
    services_down = [name for name, healthy in service_states.items() if not healthy]
    
    # Get UI error stats
    error_stats = state.error_aggregator.get_error_stats()
    
    # Get healing history
    recent_healing = state.healing_engine.healing_history[-10:]
    
    # Get startup diagnostics summary
    diagnostics_summary = None
    if state.startup_diagnostics_report:
        diagnostics_summary = {
            "timestamp": state.startup_diagnostics_report.timestamp,
            "passed": state.startup_diagnostics_report.passed,
            "warnings": state.startup_diagnostics_report.warnings,
            "failures": state.startup_diagnostics_report.failures,
            "system_ready": state.startup_diagnostics_report.system_ready,
            "critical_failures": state.startup_diagnostics_report.critical_failures,
        }
    
    # Identify blind spots (things we can't monitor)
    blind_spots = []
    
    # Check if we can reach all expected services
    expected_services = set(KNOWN_SERVICES.keys())
    monitored_services = set(service_states.keys())
    unmonitored = expected_services - monitored_services
    if unmonitored:
        blind_spots.append(f"Unmonitored services: {', '.join(unmonitored)}")
    
    # Check if Flutter apps are reporting
    flutter_apps_reporting = set()
    for error in state.error_aggregator.errors[-100:]:
        flutter_apps_reporting.add(error.get("app", "unknown"))
    
    expected_apps = {"customer", "driver", "admin"}
    apps_not_reporting = expected_apps - flutter_apps_reporting
    if apps_not_reporting and len(state.error_aggregator.errors) > 0:
        blind_spots.append(f"Apps not reporting errors: {', '.join(apps_not_reporting)}")
    
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "overall_health": "healthy" if len(services_down) == 0 and len(container_summary["errored"]) == 0 else "degraded",
        "containers": {
            "total": len(containers),
            "summary": container_summary,
            "conflicts": conflicts,
        },
        "services": {
            "total": len(service_states),
            "up": len(services_up),
            "down": len(services_down),
            "up_list": services_up,
            "down_list": services_down,
        },
        "ui_errors": {
            "total_last_hour": error_stats.get("last_hour", 0),
            "by_app": error_stats.get("by_app", {}),
            "by_severity": error_stats.get("by_severity", {}),
            "apps_reporting": list(flutter_apps_reporting),
        },
        "healing": {
            "recent_actions": [a.model_dump() for a in recent_healing],
            "total_actions": len(state.healing_engine.healing_history),
        },
        "diagnostics": diagnostics_summary,
        "blind_spots": blind_spots if blind_spots else ["None - full visibility achieved"],
        "monitoring_coverage": {
            "docker_containers": True,
            "backend_services": True,
            "flutter_ui_errors": True,
            "performance_metrics": True,
            "auto_healing": True,
        },
    }


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=SVP_PORT)

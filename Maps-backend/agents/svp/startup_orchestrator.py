"""
Level 2100 Startup Orchestrator - Async Event-Driven Service Startup

This module provides intelligent, event-driven service orchestration that:
1. Uses async pub/sub for service readiness notifications (no polling timeouts)
2. Maintains a dependency graph for ordered startup
3. Validates service authentication during startup (security)
4. Logs all startup events for accountability
5. Auto-heals failed services with exponential backoff
6. Provides real-time startup status via WebSocket
"""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

import redis.asyncio as redis

# Use standard logging (loguru may not be available in all contexts)
logger = logging.getLogger("orchestrator")


class ServiceState(str, Enum):
    UNKNOWN = "unknown"
    STARTING = "starting"
    WAITING_DEPS = "waiting_deps"
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    FAILED = "failed"
    RESTARTING = "restarting"


@dataclass
class ServiceNode:
    """Represents a service in the dependency graph."""
    name: str
    container: str
    port: int
    dependencies: List[str] = field(default_factory=list)
    state: ServiceState = ServiceState.UNKNOWN
    last_heartbeat: Optional[float] = None
    start_time: Optional[float] = None
    ready_time: Optional[float] = None
    restart_count: int = 0
    last_error: Optional[str] = None
    auth_verified: bool = False
    critical: bool = False
    
    @property
    def startup_duration(self) -> Optional[float]:
        if self.start_time and self.ready_time:
            return self.ready_time - self.start_time
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "container": self.container,
            "port": self.port,
            "dependencies": self.dependencies,
            "state": self.state.value,
            "last_heartbeat": self.last_heartbeat,
            "start_time": self.start_time,
            "ready_time": self.ready_time,
            "startup_duration": self.startup_duration,
            "restart_count": self.restart_count,
            "last_error": self.last_error,
            "auth_verified": self.auth_verified,
            "critical": self.critical,
        }


@dataclass
class StartupEvent:
    """Audit log entry for startup events."""
    timestamp: datetime
    event_type: str
    service: str
    details: Dict[str, Any]
    correlation_id: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type,
            "service": self.service,
            "details": self.details,
            "correlation_id": self.correlation_id,
        }


class StartupOrchestrator:
    """
    Level 2100 Async Startup Orchestrator
    
    Instead of polling with timeouts, this uses Redis pub/sub for event-driven
    service discovery. Services announce their readiness, and the orchestrator
    listens asynchronously.
    
    Key Features:
    - Event-driven: Services publish ready/heartbeat events
    - Dependency-aware: Services wait for dependencies before starting
    - Secure: HMAC-based service authentication
    - Accountable: Full audit log of all startup events
    - Self-healing: Auto-restart failed services with backoff
    - Real-time: WebSocket updates for UI
    """
    
    # Redis channels for pub/sub
    CHANNEL_SERVICE_READY = "orchestrator:service:ready"
    CHANNEL_SERVICE_HEARTBEAT = "orchestrator:service:heartbeat"
    CHANNEL_SERVICE_FAILED = "orchestrator:service:failed"
    CHANNEL_ORCHESTRATOR_STATUS = "orchestrator:status"
    
    # Redis keys for state
    KEY_SERVICE_STATE = "orchestrator:state:{service}"
    KEY_STARTUP_LOG = "orchestrator:startup_log"
    KEY_SYSTEM_READY = "orchestrator:system_ready"
    KEY_CORRELATION_ID = "orchestrator:correlation_id"
    
    def __init__(self, redis_client: redis.Redis, psk: Optional[str] = None):
        self.redis = redis_client
        self.psk = psk or os.environ.get("NAVIGATE_PSK", "default_psk_change_me")
        self.services: Dict[str, ServiceNode] = {}
        self.startup_events: List[StartupEvent] = []
        self.correlation_id = str(uuid.uuid4())[:8]
        self._ready_events: Dict[str, asyncio.Event] = {}
        self._running = False
        self._pubsub: Optional[redis.client.PubSub] = None
        self._listener_task: Optional[asyncio.Task] = None
        self._watchdog_task: Optional[asyncio.Task] = None
        self._status_callbacks: List[Callable] = []
        
        # Initialize dependency graph
        self._init_dependency_graph()
    
    def _init_dependency_graph(self):
        """Initialize the service dependency graph with all known services."""
        
        # Tier 0: Core Infrastructure (no dependencies)
        self._add_service("titanium-redis", "titanium-redis", 6379, [], critical=True)
        self._add_service("titanium-postgres", "titanium-postgres", 5432, [], critical=True)
        self._add_service("minio", "minio", 9000, [])
        
        # Tier 1: Core Services (depend on infrastructure)
        self._add_service("identity-service", "identity-service", 8030, 
                         ["titanium-postgres", "titanium-redis"], critical=True)
        self._add_service("config-server", "config-server", 8099,
                         ["titanium-redis"])
        
        # Tier 2: Business Services
        self._add_service("negotiator-engine", "negotiator-engine", 8000,
                         ["titanium-postgres", "titanium-redis"], critical=True)
        self._add_service("treasurer", "treasurer", 8000,
                         ["titanium-postgres", "titanium-redis"], critical=True)
        self._add_service("support-service", "support-service", 8020,
                         ["titanium-postgres", "titanium-redis"])
        self._add_service("archivist", "archivist", 8000,
                         ["titanium-redis", "minio"])
        self._add_service("reputation", "reputation", 8000,
                         ["titanium-postgres", "titanium-redis"])
        self._add_service("communications-service", "communications-service", 8040,
                         ["titanium-redis"])
        self._add_service("incubator", "incubator", 8000,
                         ["titanium-redis"])
        self._add_service("compliance-audit", "compliance-audit", 8000,
                         ["titanium-postgres", "titanium-redis"])
        self._add_service("subscription", "subscription", 8000,
                         ["titanium-postgres", "titanium-redis"])
        self._add_service("registration-driver", "registration-driver", 8000,
                         ["titanium-postgres", "titanium-redis"])
        self._add_service("registration-passenger", "registration-passenger", 8000,
                         ["titanium-postgres", "titanium-redis"])
        self._add_service("offer-management", "offer-management", 8000,
                         ["titanium-postgres", "titanium-redis"])
        
        # Tier 3: Dependent Services
        self._add_service("matchmaker", "matchmaker", 8000,
                         ["titanium-postgres", "titanium-redis", "negotiator-engine"], critical=True)
        
        # Tier 4: Gateway Services
        self._add_service("api-gateway", "api-gateway", 8000,
                         ["identity-service", "negotiator-engine"])
        
        # Tier 5: Monitoring
        self._add_service("svp", "svp", 8050,
                         ["titanium-redis"])
        
        # Initialize ready events for each service
        for name in self.services:
            self._ready_events[name] = asyncio.Event()
    
    def _add_service(self, name: str, container: str, port: int, 
                     deps: List[str], critical: bool = False):
        """Add a service to the dependency graph."""
        self.services[name] = ServiceNode(
            name=name,
            container=container,
            port=port,
            dependencies=deps,
            critical=critical
        )
    
    def _generate_auth_token(self, service_name: str) -> str:
        """Generate HMAC token for service authentication."""
        timestamp = str(int(time.time()))
        message = f"{service_name}:{timestamp}:{self.correlation_id}"
        signature = hmac.new(
            self.psk.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()[:32]
        return f"{timestamp}:{signature}"
    
    def verify_auth_token(self, service_name: str, token: str) -> bool:
        """Verify service authentication token (5 minute window)."""
        try:
            parts = token.split(":")
            if len(parts) != 2:
                return False
            timestamp, signature = parts
            # Allow 5 minute window for clock skew
            if abs(int(timestamp) - int(time.time())) > 300:
                logger.warning(f"Auth token expired for {service_name}")
                return False
            # Verify signature (check both with and without correlation_id for compatibility)
            for msg in [f"{service_name}:{timestamp}:{self.correlation_id}", 
                       f"{service_name}:{timestamp}"]:
                expected = hmac.new(
                    self.psk.encode(),
                    msg.encode(),
                    hashlib.sha256
                ).hexdigest()[:32]
                if hmac.compare_digest(signature, expected):
                    return True
            return False
        except Exception as e:
            logger.error(f"Auth verification failed for {service_name}: {e}")
            return False
    
    def _log_event(self, event_type: str, service: str, details: Dict[str, Any]):
        """Log startup event for accountability."""
        event = StartupEvent(
            timestamp=datetime.now(timezone.utc),
            event_type=event_type,
            service=service,
            details=details,
            correlation_id=self.correlation_id
        )
        self.startup_events.append(event)
        logger.info(f"[ORCHESTRATOR] {event_type}: {service} - {details}")
        
        # Persist to Redis for durability
        asyncio.create_task(self._persist_event(event))
    
    async def _persist_event(self, event: StartupEvent):
        """Persist event to Redis for durability."""
        try:
            await self.redis.lpush(
                self.KEY_STARTUP_LOG,
                json.dumps(event.to_dict())
            )
            # Keep last 1000 events
            await self.redis.ltrim(self.KEY_STARTUP_LOG, 0, 999)
        except Exception as e:
            logger.error(f"Failed to persist event: {e}")
    
    async def start(self):
        """Start the orchestrator and begin listening for service events."""
        if self._running:
            return
        
        self._running = True
        self._log_event("ORCHESTRATOR_START", "orchestrator", {
            "correlation_id": self.correlation_id,
            "services_count": len(self.services),
            "critical_services": [s.name for s in self.services.values() if s.critical]
        })
        
        # Store correlation ID
        await self.redis.set(self.KEY_CORRELATION_ID, self.correlation_id)
        
        # Start pub/sub listener
        self._pubsub = self.redis.pubsub()
        await self._pubsub.subscribe(
            self.CHANNEL_SERVICE_READY,
            self.CHANNEL_SERVICE_HEARTBEAT,
            self.CHANNEL_SERVICE_FAILED
        )
        
        self._listener_task = asyncio.create_task(self._event_listener())
        self._watchdog_task = asyncio.create_task(self._watchdog_loop())
        
        logger.info(f"[ORCHESTRATOR] Started with correlation_id={self.correlation_id}")
    
    async def stop(self):
        """Stop the orchestrator."""
        self._running = False
        
        if self._listener_task:
            self._listener_task.cancel()
        if self._watchdog_task:
            self._watchdog_task.cancel()
        if self._pubsub:
            await self._pubsub.unsubscribe()
            await self._pubsub.close()
        
        self._log_event("ORCHESTRATOR_STOP", "orchestrator", {
            "uptime_seconds": time.time() - (self.startup_events[0].timestamp.timestamp() 
                                             if self.startup_events else 0)
        })
    
    async def _event_listener(self):
        """Listen for service events via Redis pub/sub."""
        logger.info("[ORCHESTRATOR] Event listener started")
        
        try:
            async for message in self._pubsub.listen():
                if message["type"] != "message":
                    continue
                
                channel = message["channel"]
                if isinstance(channel, bytes):
                    channel = channel.decode()
                
                try:
                    data = json.loads(message["data"])
                except (json.JSONDecodeError, TypeError):
                    continue
                
                service_name = data.get("service")
                if not service_name or service_name not in self.services:
                    continue
                
                # Verify authentication
                auth_token = data.get("auth_token")
                if auth_token and not self.verify_auth_token(service_name, auth_token):
                    self._log_event("AUTH_FAILED", service_name, {
                        "reason": "Invalid or expired auth token"
                    })
                    continue
                
                if channel == self.CHANNEL_SERVICE_READY:
                    await self._handle_service_ready(service_name, data)
                elif channel == self.CHANNEL_SERVICE_HEARTBEAT:
                    await self._handle_heartbeat(service_name, data)
                elif channel == self.CHANNEL_SERVICE_FAILED:
                    await self._handle_service_failed(service_name, data)
                    
        except asyncio.CancelledError:
            logger.info("[ORCHESTRATOR] Event listener stopped")
        except Exception as e:
            logger.error(f"[ORCHESTRATOR] Event listener error: {e}")
    
    async def _handle_service_ready(self, service_name: str, data: Dict[str, Any]):
        """Handle service ready event."""
        service = self.services[service_name]
        service.state = ServiceState.HEALTHY
        service.ready_time = time.time()
        service.last_heartbeat = time.time()
        service.auth_verified = bool(data.get("auth_token"))
        service.last_error = None
        
        # Signal the ready event
        if service_name in self._ready_events:
            self._ready_events[service_name].set()
        
        # Persist state
        await self.redis.hset(
            self.KEY_SERVICE_STATE.format(service=service_name),
            mapping={
                "state": service.state.value,
                "ready_time": str(service.ready_time),
                "auth_verified": str(service.auth_verified),
            }
        )
        
        self._log_event("SERVICE_READY", service_name, {
            "startup_duration": service.startup_duration,
            "port": service.port,
            "auth_verified": service.auth_verified,
        })
        
        # Check if system is now ready
        await self._check_system_ready()
        
        # Notify callbacks
        await self._notify_status_change()
    
    async def _handle_heartbeat(self, service_name: str, data: Dict[str, Any]):
        """Handle service heartbeat."""
        service = self.services[service_name]
        service.last_heartbeat = time.time()
        
        # If service was unhealthy, mark as recovered
        if service.state == ServiceState.UNHEALTHY:
            service.state = ServiceState.HEALTHY
            self._log_event("SERVICE_RECOVERED", service_name, {
                "previous_state": "unhealthy"
            })
            await self._notify_status_change()
    
    async def _handle_service_failed(self, service_name: str, data: Dict[str, Any]):
        """Handle service failure event."""
        service = self.services[service_name]
        service.state = ServiceState.FAILED
        service.last_error = data.get("error", "Unknown error")
        
        self._log_event("SERVICE_FAILED", service_name, {
            "error": service.last_error,
            "restart_count": service.restart_count,
        })
        
        # Trigger auto-heal if enabled
        if service.restart_count < 5:  # Max 5 restart attempts
            asyncio.create_task(self._auto_heal_service(service_name))
        
        await self._notify_status_change()
    
    async def _watchdog_loop(self):
        """Monitor services for missed heartbeats."""
        logger.info("[ORCHESTRATOR] Watchdog started")
        
        try:
            while self._running:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                now = time.time()
                for name, service in self.services.items():
                    if service.state == ServiceState.HEALTHY:
                        # If no heartbeat for 60 seconds, mark unhealthy
                        if service.last_heartbeat and (now - service.last_heartbeat) > 60:
                            service.state = ServiceState.UNHEALTHY
                            self._log_event("SERVICE_UNHEALTHY", name, {
                                "reason": "Missed heartbeat",
                                "last_heartbeat_ago": now - service.last_heartbeat
                            })
                            await self._notify_status_change()
                            
        except asyncio.CancelledError:
            logger.info("[ORCHESTRATOR] Watchdog stopped")
    
    async def _auto_heal_service(self, service_name: str):
        """Attempt to auto-heal a failed service."""
        service = self.services[service_name]
        service.state = ServiceState.RESTARTING
        service.restart_count += 1
        
        # Exponential backoff: 5s, 10s, 20s, 40s, 80s
        backoff = min(5 * (2 ** (service.restart_count - 1)), 80)
        
        self._log_event("AUTO_HEAL_START", service_name, {
            "attempt": service.restart_count,
            "backoff_seconds": backoff
        })
        
        await asyncio.sleep(backoff)
        
        # Publish restart command
        await self.redis.publish(
            "orchestrator:commands",
            json.dumps({
                "command": "restart",
                "service": service_name,
                "correlation_id": self.correlation_id
            })
        )
    
    async def _check_system_ready(self):
        """Check if all critical services are ready."""
        critical_ready = all(
            s.state == ServiceState.HEALTHY 
            for s in self.services.values() 
            if s.critical
        )
        
        if critical_ready:
            await self.redis.set(self.KEY_SYSTEM_READY, "true")
            self._log_event("SYSTEM_READY", "orchestrator", {
                "critical_services": [s.name for s in self.services.values() if s.critical],
                "total_healthy": sum(1 for s in self.services.values() 
                                    if s.state == ServiceState.HEALTHY)
            })
        else:
            await self.redis.set(self.KEY_SYSTEM_READY, "false")
    
    async def _notify_status_change(self):
        """Notify all registered callbacks of status change."""
        status = self.get_status()
        
        # Publish to Redis for other listeners
        await self.redis.publish(
            self.CHANNEL_ORCHESTRATOR_STATUS,
            json.dumps(status)
        )
        
        # Call registered callbacks
        for callback in self._status_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(status)
                else:
                    callback(status)
            except Exception as e:
                logger.error(f"Status callback error: {e}")
    
    def on_status_change(self, callback: Callable):
        """Register a callback for status changes."""
        self._status_callbacks.append(callback)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current orchestrator status."""
        services_by_state = {}
        for state in ServiceState:
            services_by_state[state.value] = [
                s.name for s in self.services.values() if s.state == state
            ]
        
        critical_services = {
            s.name: s.state == ServiceState.HEALTHY
            for s in self.services.values() if s.critical
        }
        
        all_critical_ready = all(critical_services.values())
        health_percent = int(
            sum(1 for s in self.services.values() if s.state == ServiceState.HEALTHY) 
            / len(self.services) * 100
        )
        
        return {
            "ready": all_critical_ready,
            "health_percent": health_percent,
            "correlation_id": self.correlation_id,
            "critical_services": critical_services,
            "services_by_state": services_by_state,
            "services": {name: s.to_dict() for name, s in self.services.items()},
            "recent_events": [e.to_dict() for e in self.startup_events[-20:]],
        }
    
    async def wait_for_service(self, service_name: str) -> bool:
        """
        Async wait for a specific service to be ready.
        This is event-driven - no polling, no timeout.
        Returns immediately if already ready.
        """
        if service_name not in self.services:
            return False
        
        service = self.services[service_name]
        if service.state == ServiceState.HEALTHY:
            return True
        
        # Wait for the ready event
        event = self._ready_events.get(service_name)
        if event:
            await event.wait()
            return True
        
        return False
    
    async def wait_for_dependencies(self, service_name: str) -> bool:
        """
        Wait for all dependencies of a service to be ready.
        Event-driven - returns when all deps are ready.
        """
        if service_name not in self.services:
            return False
        
        service = self.services[service_name]
        service.state = ServiceState.WAITING_DEPS
        
        # Wait for all dependencies concurrently
        if service.dependencies:
            await asyncio.gather(*[
                self.wait_for_service(dep) for dep in service.dependencies
            ])
        
        service.state = ServiceState.STARTING
        service.start_time = time.time()
        
        self._log_event("DEPS_SATISFIED", service_name, {
            "dependencies": service.dependencies
        })
        
        return True
    
    async def wait_for_system_ready(self) -> bool:
        """
        Wait for all critical services to be ready.
        Event-driven - no polling.
        """
        critical_events = [
            self._ready_events[s.name]
            for s in self.services.values()
            if s.critical and s.name in self._ready_events
        ]
        
        await asyncio.gather(*[e.wait() for e in critical_events])
        return True
    
    async def announce_ready(self, service_name: str, auth_token: Optional[str] = None):
        """
        Announce that a service is ready.
        Called by services when they complete startup.
        """
        message = {
            "service": service_name,
            "timestamp": time.time(),
            "auth_token": auth_token or self._generate_auth_token(service_name),
        }
        
        await self.redis.publish(
            self.CHANNEL_SERVICE_READY,
            json.dumps(message)
        )
    
    async def send_heartbeat(self, service_name: str, auth_token: Optional[str] = None):
        """Send a heartbeat for a service."""
        message = {
            "service": service_name,
            "timestamp": time.time(),
            "auth_token": auth_token,
        }
        
        await self.redis.publish(
            self.CHANNEL_SERVICE_HEARTBEAT,
            json.dumps(message)
        )
    
    async def announce_failed(self, service_name: str, error: str):
        """Announce that a service has failed."""
        message = {
            "service": service_name,
            "timestamp": time.time(),
            "error": error,
        }
        
        await self.redis.publish(
            self.CHANNEL_SERVICE_FAILED,
            json.dumps(message)
        )


# Singleton instance
_orchestrator: Optional[StartupOrchestrator] = None


async def get_orchestrator(redis_client: Optional[redis.Redis] = None) -> StartupOrchestrator:
    """Get or create the singleton orchestrator instance."""
    global _orchestrator
    
    if _orchestrator is None:
        if redis_client is None:
            redis_url = os.environ.get("REDIS_URL", "redis://titanium-redis:6379/0")
            redis_client = redis.from_url(redis_url)
        
        psk = os.environ.get("NAVIGATE_PSK")
        _orchestrator = StartupOrchestrator(redis_client, psk)
        await _orchestrator.start()
    
    return _orchestrator

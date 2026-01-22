"""
Level 2100 Service Lifecycle Manager

This module provides async event-driven service registration for all microservices.
Services use this to:
1. Wait for dependencies before starting
2. Announce readiness when startup completes
3. Send periodic heartbeats
4. Report failures for auto-healing

Usage in any service's lifespan:

    from shared.service_lifecycle import ServiceLifecycle
    
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        lifecycle = ServiceLifecycle("my-service", ["titanium-redis", "titanium-postgres"])
        await lifecycle.start()
        
        # Wait for dependencies (async, no timeout)
        await lifecycle.wait_for_dependencies()
        
        # ... initialize your service ...
        
        # Announce ready
        await lifecycle.announce_ready()
        
        yield
        
        await lifecycle.stop()
"""

import asyncio
import hashlib
import hmac
import json
import os
import socket
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

import redis.asyncio as redis
from loguru import logger


class ServiceLifecycle:
    """
    Manages service lifecycle with async event-driven architecture.
    
    Features:
    - Async dependency waiting (no polling timeouts)
    - HMAC-authenticated announcements
    - Automatic heartbeat publishing
    - Graceful shutdown handling
    """
    
    # Redis channels (must match StartupOrchestrator)
    CHANNEL_SERVICE_READY = "orchestrator:service:ready"
    CHANNEL_SERVICE_HEARTBEAT = "orchestrator:service:heartbeat"
    CHANNEL_SERVICE_FAILED = "orchestrator:service:failed"
    CHANNEL_ORCHESTRATOR_STATUS = "orchestrator:status"
    
    # Redis keys
    KEY_SERVICE_STATE = "orchestrator:state:{service}"
    KEY_SYSTEM_READY = "orchestrator:system_ready"
    
    def __init__(
        self,
        service_name: str,
        dependencies: Optional[List[str]] = None,
        port: int = 8000,
        redis_url: Optional[str] = None,
        psk: Optional[str] = None,
        heartbeat_interval: int = 30,
    ):
        self.service_name = service_name
        self.dependencies = dependencies or []
        self.port = port
        self.redis_url = redis_url or os.environ.get(
            "REDIS_URL", "redis://titanium-redis:6379/0"
        )
        self.psk = psk or os.environ.get("NAVIGATE_PSK", "default_psk_change_me")
        self.heartbeat_interval = heartbeat_interval
        
        self.redis: Optional[redis.Redis] = None
        self._pubsub: Optional[redis.client.PubSub] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._listener_task: Optional[asyncio.Task] = None
        self._running = False
        self._ready = False
        self._dep_events: Dict[str, asyncio.Event] = {}
        self._hostname = socket.gethostname()
        self._start_time = time.time()
    
    def _generate_auth_token(self) -> str:
        """Generate HMAC authentication token."""
        timestamp = str(int(time.time()))
        message = f"{self.service_name}:{timestamp}"
        signature = hmac.new(
            self.psk.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()[:32]
        return f"{timestamp}:{signature}"
    
    async def start(self):
        """Initialize Redis connection and start listeners."""
        if self._running:
            return
        
        self._running = True
        self._start_time = time.time()
        
        # Connect to Redis
        self.redis = redis.from_url(self.redis_url)
        
        # Initialize dependency events
        for dep in self.dependencies:
            self._dep_events[dep] = asyncio.Event()
        
        # Subscribe to orchestrator status for dependency updates
        self._pubsub = self.redis.pubsub()
        await self._pubsub.subscribe(self.CHANNEL_ORCHESTRATOR_STATUS)
        
        # Start listener for dependency updates
        self._listener_task = asyncio.create_task(self._status_listener())
        
        # Check current state of dependencies
        await self._check_current_dep_states()
        
        logger.info(f"[{self.service_name}] Lifecycle manager started")
    
    async def stop(self):
        """Graceful shutdown."""
        self._running = False
        self._ready = False
        
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        
        if self._listener_task:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
        
        if self._pubsub:
            await self._pubsub.unsubscribe()
            await self._pubsub.close()
        
        if self.redis:
            await self.redis.close()
        
        logger.info(f"[{self.service_name}] Lifecycle manager stopped")
    
    async def _check_current_dep_states(self):
        """Check current state of dependencies from Redis."""
        for dep in self.dependencies:
            try:
                state = await self.redis.hget(
                    self.KEY_SERVICE_STATE.format(service=dep),
                    "state"
                )
                if state and state.decode() == "healthy":
                    self._dep_events[dep].set()
                    logger.debug(f"[{self.service_name}] Dependency {dep} already healthy")
            except Exception as e:
                logger.debug(f"[{self.service_name}] Could not check {dep} state: {e}")
    
    async def _status_listener(self):
        """Listen for orchestrator status updates."""
        try:
            async for message in self._pubsub.listen():
                if message["type"] != "message":
                    continue
                
                try:
                    data = json.loads(message["data"])
                    services = data.get("services", {})
                    
                    # Check if any of our dependencies became ready
                    for dep in self.dependencies:
                        if dep in services:
                            state = services[dep].get("state")
                            if state == "healthy":
                                self._dep_events[dep].set()
                                
                except (json.JSONDecodeError, TypeError):
                    continue
                    
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"[{self.service_name}] Status listener error: {e}")
    
    async def wait_for_dependencies(self, timeout: Optional[float] = None) -> bool:
        """
        Wait for all dependencies to be ready.
        
        This is async event-driven - no polling.
        If timeout is None, waits indefinitely (recommended for Level 2100).
        """
        if not self.dependencies:
            logger.info(f"[{self.service_name}] No dependencies to wait for")
            return True
        
        logger.info(f"[{self.service_name}] Waiting for dependencies: {self.dependencies}")
        
        try:
            # Wait for all dependency events
            wait_tasks = [self._dep_events[dep].wait() for dep in self.dependencies]
            
            if timeout:
                await asyncio.wait_for(
                    asyncio.gather(*wait_tasks),
                    timeout=timeout
                )
            else:
                await asyncio.gather(*wait_tasks)
            
            logger.info(f"[{self.service_name}] All dependencies ready")
            return True
            
        except asyncio.TimeoutError:
            missing = [dep for dep in self.dependencies 
                      if not self._dep_events[dep].is_set()]
            logger.warning(f"[{self.service_name}] Timeout waiting for: {missing}")
            return False
    
    async def announce_ready(self, metadata: Optional[Dict[str, Any]] = None):
        """
        Announce that this service is ready.
        Starts the heartbeat loop.
        """
        self._ready = True
        
        message = {
            "service": self.service_name,
            "timestamp": time.time(),
            "auth_token": self._generate_auth_token(),
            "hostname": self._hostname,
            "port": self.port,
            "startup_duration": time.time() - self._start_time,
            "metadata": metadata or {},
        }
        
        await self.redis.publish(
            self.CHANNEL_SERVICE_READY,
            json.dumps(message)
        )
        
        # Update state in Redis
        await self.redis.hset(
            self.KEY_SERVICE_STATE.format(service=self.service_name),
            mapping={
                "state": "healthy",
                "ready_time": str(time.time()),
                "hostname": self._hostname,
                "port": str(self.port),
            }
        )
        
        # Start heartbeat loop
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        logger.info(f"[{self.service_name}] Announced ready (startup: {time.time() - self._start_time:.2f}s)")
    
    async def _heartbeat_loop(self):
        """Send periodic heartbeats."""
        try:
            while self._running and self._ready:
                await asyncio.sleep(self.heartbeat_interval)
                
                message = {
                    "service": self.service_name,
                    "timestamp": time.time(),
                    "auth_token": self._generate_auth_token(),
                }
                
                await self.redis.publish(
                    self.CHANNEL_SERVICE_HEARTBEAT,
                    json.dumps(message)
                )
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"[{self.service_name}] Heartbeat error: {e}")
    
    async def announce_failed(self, error: str):
        """Announce that this service has failed."""
        self._ready = False
        
        message = {
            "service": self.service_name,
            "timestamp": time.time(),
            "error": error,
        }
        
        await self.redis.publish(
            self.CHANNEL_SERVICE_FAILED,
            json.dumps(message)
        )
        
        # Update state in Redis
        await self.redis.hset(
            self.KEY_SERVICE_STATE.format(service=self.service_name),
            mapping={
                "state": "failed",
                "error": error,
                "failed_time": str(time.time()),
            }
        )
        
        logger.error(f"[{self.service_name}] Announced failure: {error}")
    
    async def wait_for_system_ready(self) -> bool:
        """Wait for the entire system to be ready."""
        while self._running:
            try:
                ready = await self.redis.get(self.KEY_SYSTEM_READY)
                if ready and ready.decode() == "true":
                    return True
            except Exception:
                pass
            await asyncio.sleep(1)
        return False


@asynccontextmanager
async def managed_lifecycle(
    service_name: str,
    dependencies: Optional[List[str]] = None,
    port: int = 8000,
):
    """
    Context manager for service lifecycle.
    
    Usage:
        async with managed_lifecycle("my-service", ["redis", "postgres"]) as lifecycle:
            # Dependencies are ready, service is announced
            yield
    """
    lifecycle = ServiceLifecycle(service_name, dependencies, port)
    
    try:
        await lifecycle.start()
        await lifecycle.wait_for_dependencies()
        await lifecycle.announce_ready()
        yield lifecycle
    except Exception as e:
        await lifecycle.announce_failed(str(e))
        raise
    finally:
        await lifecycle.stop()


# Convenience function for simple integration
async def register_service(
    service_name: str,
    dependencies: Optional[List[str]] = None,
    port: int = 8000,
) -> ServiceLifecycle:
    """
    Quick registration for services.
    
    Usage:
        lifecycle = await register_service("my-service", ["redis"])
        # ... do work ...
        await lifecycle.stop()
    """
    lifecycle = ServiceLifecycle(service_name, dependencies, port)
    await lifecycle.start()
    await lifecycle.wait_for_dependencies()
    await lifecycle.announce_ready()
    return lifecycle

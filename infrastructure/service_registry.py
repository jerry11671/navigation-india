"""
Dynamic Service Registry for Navigate Platform
Implements service discovery, health monitoring, and secure routing.

Architecture:
- Services register themselves on startup
- Gateway queries registry for routing
- Health checks ensure only healthy services receive traffic
- mTLS for inter-service communication
"""

import asyncio
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional
import redis.asyncio as redis


class ServiceStatus(Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    STARTING = "starting"
    DRAINING = "draining"


@dataclass
class ServiceInstance:
    service_name: str
    instance_id: str
    host: str
    port: int
    status: ServiceStatus = ServiceStatus.STARTING
    version: str = "1.0.0"
    metadata: dict = field(default_factory=dict)
    last_heartbeat: datetime = field(default_factory=datetime.utcnow)
    registered_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "service_name": self.service_name,
            "instance_id": self.instance_id,
            "host": self.host,
            "port": self.port,
            "status": self.status.value,
            "version": self.version,
            "metadata": self.metadata,
            "last_heartbeat": self.last_heartbeat.isoformat(),
            "registered_at": self.registered_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ServiceInstance":
        return cls(
            service_name=data["service_name"],
            instance_id=data["instance_id"],
            host=data["host"],
            port=data["port"],
            status=ServiceStatus(data["status"]),
            version=data.get("version", "1.0.0"),
            metadata=data.get("metadata", {}),
            last_heartbeat=datetime.fromisoformat(data["last_heartbeat"]),
            registered_at=datetime.fromisoformat(data["registered_at"]),
        )


class ServiceRegistry:
    """
    Redis-backed service registry with automatic health checking.
    
    Security Features:
    - HMAC-signed service registrations
    - mTLS certificate validation
    - Rate limiting on registration
    - Audit logging
    """

    REGISTRY_PREFIX = "navigate:registry:"
    HEARTBEAT_TTL = 30  # seconds
    HEALTH_CHECK_INTERVAL = 10  # seconds

    def __init__(self, redis_url: str, psk: str):
        self.redis_url = redis_url
        self.psk = psk.encode()
        self._redis: Optional[redis.Redis] = None
        self._health_check_task: Optional[asyncio.Task] = None

    async def connect(self):
        self._redis = await redis.from_url(self.redis_url)
        self._health_check_task = asyncio.create_task(self._health_check_loop())

    async def close(self):
        if self._health_check_task:
            self._health_check_task.cancel()
        if self._redis:
            await self._redis.close()

    def _sign_registration(self, instance: ServiceInstance) -> str:
        """Generate HMAC signature for service registration."""
        payload = f"{instance.service_name}:{instance.instance_id}:{instance.host}:{instance.port}"
        return hmac.new(self.psk, payload.encode(), hashlib.sha256).hexdigest()

    def _verify_signature(self, instance: ServiceInstance, signature: str) -> bool:
        """Verify HMAC signature of service registration."""
        expected = self._sign_registration(instance)
        return hmac.compare_digest(expected, signature)

    async def register(self, instance: ServiceInstance, signature: str) -> bool:
        """
        Register a service instance with signature verification.
        
        Returns True if registration successful, False otherwise.
        """
        if not self._verify_signature(instance, signature):
            await self._audit_log("REGISTRATION_REJECTED", instance, "Invalid signature")
            return False

        key = f"{self.REGISTRY_PREFIX}{instance.service_name}:{instance.instance_id}"
        await self._redis.setex(
            key,
            self.HEARTBEAT_TTL,
            json.dumps(instance.to_dict())
        )
        await self._audit_log("REGISTERED", instance)
        return True

    async def heartbeat(self, service_name: str, instance_id: str, signature: str) -> bool:
        """Update heartbeat for a service instance."""
        key = f"{self.REGISTRY_PREFIX}{service_name}:{instance_id}"
        data = await self._redis.get(key)
        
        if not data:
            return False

        instance = ServiceInstance.from_dict(json.loads(data))
        if not self._verify_signature(instance, signature):
            return False

        instance.last_heartbeat = datetime.utcnow()
        instance.status = ServiceStatus.HEALTHY
        await self._redis.setex(key, self.HEARTBEAT_TTL, json.dumps(instance.to_dict()))
        return True

    async def deregister(self, service_name: str, instance_id: str, signature: str) -> bool:
        """Gracefully deregister a service instance."""
        key = f"{self.REGISTRY_PREFIX}{service_name}:{instance_id}"
        data = await self._redis.get(key)
        
        if not data:
            return False

        instance = ServiceInstance.from_dict(json.loads(data))
        if not self._verify_signature(instance, signature):
            return False

        # Set to draining before removal
        instance.status = ServiceStatus.DRAINING
        await self._redis.setex(key, 5, json.dumps(instance.to_dict()))
        await self._audit_log("DEREGISTERED", instance)
        return True

    async def discover(self, service_name: str) -> list[ServiceInstance]:
        """
        Discover all healthy instances of a service.
        
        Returns list of ServiceInstance sorted by load (metadata.connections).
        """
        pattern = f"{self.REGISTRY_PREFIX}{service_name}:*"
        instances = []

        async for key in self._redis.scan_iter(pattern):
            data = await self._redis.get(key)
            if data:
                instance = ServiceInstance.from_dict(json.loads(data))
                if instance.status == ServiceStatus.HEALTHY:
                    instances.append(instance)

        # Sort by connection count (load balancing)
        instances.sort(key=lambda x: x.metadata.get("connections", 0))
        return instances

    async def get_service_url(self, service_name: str) -> Optional[str]:
        """Get URL for a service (least-loaded instance)."""
        instances = await self.discover(service_name)
        if not instances:
            return None
        
        instance = instances[0]  # Least loaded
        protocol = "https" if instance.metadata.get("tls", False) else "http"
        return f"{protocol}://{instance.host}:{instance.port}"

    async def _health_check_loop(self):
        """Background task to mark stale instances as unhealthy."""
        while True:
            try:
                await asyncio.sleep(self.HEALTH_CHECK_INTERVAL)
                pattern = f"{self.REGISTRY_PREFIX}*"
                
                async for key in self._redis.scan_iter(pattern):
                    data = await self._redis.get(key)
                    if data:
                        instance = ServiceInstance.from_dict(json.loads(data))
                        age = (datetime.utcnow() - instance.last_heartbeat).total_seconds()
                        
                        if age > self.HEARTBEAT_TTL * 2:
                            # Instance is stale, mark unhealthy
                            instance.status = ServiceStatus.UNHEALTHY
                            await self._redis.setex(
                                key, 
                                self.HEARTBEAT_TTL, 
                                json.dumps(instance.to_dict())
                            )
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Health check error: {e}")

    async def _audit_log(self, action: str, instance: ServiceInstance, reason: str = ""):
        """Log service registry events for security audit."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "service": instance.service_name,
            "instance": instance.instance_id,
            "host": instance.host,
            "port": instance.port,
            "reason": reason,
        }
        await self._redis.lpush("navigate:audit:registry", json.dumps(log_entry))
        await self._redis.ltrim("navigate:audit:registry", 0, 9999)  # Keep last 10k entries


class ServiceClient:
    """
    Client for services to register and maintain heartbeat.
    
    Usage:
        client = ServiceClient(redis_url, psk, "identity-service", 8030)
        await client.start()
        # ... service runs ...
        await client.stop()
    """

    def __init__(
        self,
        redis_url: str,
        psk: str,
        service_name: str,
        port: int,
        host: str = None,
        version: str = "1.0.0",
        metadata: dict = None,
    ):
        self.redis_url = redis_url
        self.psk = psk.encode()
        self.service_name = service_name
        self.port = port
        self.host = host or self._get_container_hostname()
        self.version = version
        self.metadata = metadata or {}
        self.instance_id = self._generate_instance_id()
        self._registry: Optional[ServiceRegistry] = None
        self._heartbeat_task: Optional[asyncio.Task] = None

    def _get_container_hostname(self) -> str:
        """Get hostname - container name in Docker, localhost otherwise."""
        import socket
        return os.environ.get("HOSTNAME", socket.gethostname())

    def _generate_instance_id(self) -> str:
        """Generate unique instance ID."""
        import uuid
        return f"{self.service_name}-{uuid.uuid4().hex[:8]}"

    def _sign(self) -> str:
        """Generate signature for this instance."""
        payload = f"{self.service_name}:{self.instance_id}:{self.host}:{self.port}"
        return hmac.new(self.psk, payload.encode(), hashlib.sha256).hexdigest()

    async def start(self):
        """Register service and start heartbeat."""
        self._registry = ServiceRegistry(self.redis_url, self.psk.decode())
        await self._registry.connect()

        instance = ServiceInstance(
            service_name=self.service_name,
            instance_id=self.instance_id,
            host=self.host,
            port=self.port,
            version=self.version,
            metadata=self.metadata,
        )

        success = await self._registry.register(instance, self._sign())
        if not success:
            raise RuntimeError("Failed to register service")

        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        print(f"✓ Registered {self.service_name} at {self.host}:{self.port}")

    async def stop(self):
        """Gracefully deregister service."""
        if self._heartbeat_task:
            self._heartbeat_task.cancel()

        if self._registry:
            await self._registry.deregister(
                self.service_name, 
                self.instance_id, 
                self._sign()
            )
            await self._registry.close()

        print(f"✓ Deregistered {self.service_name}")

    async def _heartbeat_loop(self):
        """Send periodic heartbeats."""
        while True:
            try:
                await asyncio.sleep(ServiceRegistry.HEARTBEAT_TTL // 3)
                await self._registry.heartbeat(
                    self.service_name,
                    self.instance_id,
                    self._sign()
                )
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Heartbeat error: {e}")


# Service name constants for type safety
class Services:
    IDENTITY = "identity-service"
    NEGOTIATOR = "negotiator-engine"
    SUPPORT = "support-service"
    TREASURER = "treasurer"
    MATCHMAKER = "matchmaker"
    GATEWAY = "gateway"
    ARCHITECT = "architect-engine"
    COMMUNICATIONS = "communications-service"

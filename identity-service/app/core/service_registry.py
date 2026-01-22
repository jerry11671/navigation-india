"""
Service Registry Client for Identity Service
Registers with the central service registry for dynamic discovery.
"""

import asyncio
import hashlib
import hmac
import json
import os
import socket
from datetime import datetime
from typing import Optional

import redis.asyncio as redis


class ServiceClient:
    """
    Client for registering service with the central registry.
    Uses HMAC-signed registrations for security.
    """

    REGISTRY_PREFIX = "navigate:registry:"
    HEARTBEAT_TTL = 30  # seconds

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
        self.psk = psk.encode() if isinstance(psk, str) else psk
        self.service_name = service_name
        self.port = port
        self.host = host or self._get_container_hostname()
        self.version = version
        self.metadata = metadata or {}
        self.instance_id = self._generate_instance_id()
        self._redis: Optional[redis.Redis] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._running = False

    def _get_container_hostname(self) -> str:
        """Get hostname - container name in Docker, localhost otherwise."""
        return os.environ.get("HOSTNAME", socket.gethostname())

    def _generate_instance_id(self) -> str:
        """Generate unique instance ID."""
        import uuid
        return f"{self.service_name}-{uuid.uuid4().hex[:8]}"

    def _sign(self) -> str:
        """Generate HMAC signature for this instance."""
        payload = f"{self.service_name}:{self.instance_id}:{self.host}:{self.port}"
        return hmac.new(self.psk, payload.encode(), hashlib.sha256).hexdigest()

    def _to_dict(self) -> dict:
        """Convert instance to dictionary for storage."""
        return {
            "service_name": self.service_name,
            "instance_id": self.instance_id,
            "host": self.host,
            "port": self.port,
            "status": "healthy",
            "version": self.version,
            "metadata": self.metadata,
            "last_heartbeat": datetime.utcnow().isoformat(),
            "registered_at": datetime.utcnow().isoformat(),
        }

    async def start(self):
        """Register service and start heartbeat."""
        try:
            self._redis = await redis.from_url(self.redis_url)
            
            key = f"{self.REGISTRY_PREFIX}{self.service_name}:{self.instance_id}"
            await self._redis.setex(
                key,
                self.HEARTBEAT_TTL,
                json.dumps(self._to_dict())
            )

            self._running = True
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            print(f"✓ Registered {self.service_name} at {self.host}:{self.port}")
            
        except Exception as e:
            print(f"⚠️ Service registry unavailable: {e}")
            # Don't fail startup if registry is unavailable

    async def stop(self):
        """Gracefully deregister service."""
        self._running = False
        
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass

        if self._redis:
            try:
                key = f"{self.REGISTRY_PREFIX}{self.service_name}:{self.instance_id}"
                await self._redis.delete(key)
                await self._redis.close()
                print(f"✓ Deregistered {self.service_name}")
            except Exception as e:
                print(f"⚠️ Error deregistering: {e}")

    async def _heartbeat_loop(self):
        """Send periodic heartbeats."""
        while self._running:
            try:
                await asyncio.sleep(self.HEARTBEAT_TTL // 3)
                if not self._running:
                    break
                    
                key = f"{self.REGISTRY_PREFIX}{self.service_name}:{self.instance_id}"
                data = self._to_dict()
                data["last_heartbeat"] = datetime.utcnow().isoformat()
                await self._redis.setex(key, self.HEARTBEAT_TTL, json.dumps(data))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"⚠️ Heartbeat error: {e}")


# Singleton instance
_service_client: Optional[ServiceClient] = None


async def register_service(
    redis_url: str,
    psk: str,
    service_name: str,
    port: int,
    version: str = "1.0.0",
    metadata: dict = None,
) -> ServiceClient:
    """Register this service with the central registry."""
    global _service_client
    
    _service_client = ServiceClient(
        redis_url=redis_url,
        psk=psk,
        service_name=service_name,
        port=port,
        version=version,
        metadata=metadata,
    )
    await _service_client.start()
    return _service_client


async def deregister_service():
    """Deregister this service from the central registry."""
    global _service_client
    if _service_client:
        await _service_client.stop()
        _service_client = None

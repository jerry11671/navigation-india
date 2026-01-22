"""
Service Registry Client for Dynamic Service Discovery
"""
import asyncio
import logging
import hmac
import hashlib
import json
from typing import Optional
import httpx
import redis.asyncio as aioredis

from app.core.config import config

logger = logging.getLogger(__name__)


class ServiceRegistryClient:
    """Client for registering with Navigate service discovery"""
    
    def __init__(self):
        self.service_name = config.SERVICE_NAME
        self.service_port = config.SERVICE_PORT
        self.psk = config.NAVIGATE_PSK
        self.redis_client: Optional[aioredis.Redis] = None
        self.instance_id = f"{self.service_name}-{config.SERVICE_PORT}"
        self.registered = False
    
    async def _get_redis(self) -> aioredis.Redis:
        """Get Redis client"""
        if not self.redis_client:
            self.redis_client = await aioredis.from_url(
                f"redis://{config.REDIS_HOST}:{config.REDIS_PORT}/{config.REDIS_DB}",
                password=config.REDIS_PASSWORD,
                decode_responses=True
            )
        return self.redis_client
    
    def _generate_signature(self, data: dict) -> str:
        """Generate HMAC signature for service registration"""
        if not self.psk:
            return ""
        
        payload = json.dumps(data, sort_keys=True)
        signature = hmac.new(
            self.psk.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    async def register(self):
        """Register service with service discovery"""
        if not self.psk:
            logger.warning("NAVIGATE_PSK not set, skipping service registration")
            return
        
        try:
            redis = await self._get_redis()
            
            registration_data = {
                "service": self.service_name,
                "instance_id": self.instance_id,
                "port": self.service_port,
                "host": config.SERVICE_HOST
            }
            
            signature = self._generate_signature(registration_data)
            registration_data["signature"] = signature
            
            # Store in Redis
            key = f"navigate:registry:{self.service_name}:{self.instance_id}"
            await redis.setex(
                key,
                30,  # 30 second TTL
                json.dumps(registration_data)
            )
            
            self.registered = True
            logger.info(f"Registered {self.service_name} with service discovery")
            
        except Exception as e:
            logger.error(f"Failed to register with service discovery: {e}")
    
    async def unregister(self):
        """Unregister service from service discovery"""
        if not self.registered:
            return
        
        try:
            redis = await self._get_redis()
            key = f"navigate:registry:{self.service_name}:{self.instance_id}"
            await redis.delete(key)
            
            self.registered = False
            logger.info(f"Unregistered {self.service_name} from service discovery")
            
        except Exception as e:
            logger.error(f"Failed to unregister from service discovery: {e}")
    
    async def heartbeat(self):
        """Send heartbeat to maintain registration"""
        if not self.registered:
            await self.register()
        else:
            try:
                redis = await self._get_redis()
                key = f"navigate:registry:{self.service_name}:{self.instance_id}"
                
                # Check if key exists
                exists = await redis.exists(key)
                if not exists:
                    # Re-register if key expired
                    await self.register()
                else:
                    # Refresh TTL
                    await redis.expire(key, 30)
            
            except Exception as e:
                logger.error(f"Heartbeat failed: {e}")
                self.registered = False
    
    async def heartbeat_loop(self):
        """Background task for sending heartbeats"""
        while True:
            await asyncio.sleep(10)  # Send heartbeat every 10 seconds
            await self.heartbeat()


# Singleton instance
service_client = ServiceRegistryClient()

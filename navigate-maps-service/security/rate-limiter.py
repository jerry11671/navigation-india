"""
Enhanced Rate Limiting with IP + API Key
Fixes: DDoS vulnerability, needs both IP and API key rate limiting
"""

from fastapi import Request, HTTPException
from typing import Optional
import redis.asyncio as redis
import time
import hashlib

class AdvancedRateLimiter:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def check_rate_limit(
        self,
        request: Request,
        api_key: Optional[str],
        limits: dict
    ) -> bool:
        """
        Multi-layer rate limiting:
        1. Per IP address (prevents DDoS)
        2. Per API key (prevents abuse)
        3. Per endpoint (prevents specific endpoint hammering)
        """
        ip_address = request.client.host
        endpoint = request.url.path
        current_minute = int(time.time() // 60)
        
        # Layer 1: IP-based rate limiting (aggressive)
        ip_key = f"ratelimit:ip:{ip_address}:{current_minute}"
        ip_count = await self.redis.incr(ip_key)
        if ip_count == 1:
            await self.redis.expire(ip_key, 60)
        
        ip_limit = limits.get("ip_per_minute", 100)
        if ip_count > ip_limit:
            raise HTTPException(
                status_code=429,
                detail=f"IP rate limit exceeded. Max {ip_limit} requests/min"
            )
        
        # Layer 2: API key-based rate limiting
        if api_key:
            key_key = f"ratelimit:key:{api_key}:{current_minute}"
            key_count = await self.redis.incr(key_key)
            if key_count == 1:
                await self.redis.expire(key_key, 60)
            
            key_limit = limits.get("key_per_minute", 1000)
            if key_count > key_limit:
                raise HTTPException(
                    status_code=429,
                    detail=f"API key rate limit exceeded. Max {key_limit} requests/min"
                )
        
        # Layer 3: Endpoint-specific rate limiting
        endpoint_hash = hashlib.md5(endpoint.encode()).hexdigest()[:8]
        endpoint_key = f"ratelimit:endpoint:{endpoint_hash}:{current_minute}"
        endpoint_count = await self.redis.incr(endpoint_key)
        if endpoint_count == 1:
            await self.redis.expire(endpoint_key, 60)
        
        endpoint_limit = limits.get("endpoint_per_minute", 500)
        if endpoint_count > endpoint_limit:
            raise HTTPException(
                status_code=429,
                detail=f"Endpoint rate limit exceeded"
            )
        
        # Layer 4: Sliding window for burst protection
        window_key = f"ratelimit:window:{ip_address}"
        await self._sliding_window_check(window_key, limits.get("burst_per_second", 10))
        
        return True
    
    async def _sliding_window_check(self, key: str, limit: int):
        """Sliding window rate limiting for burst protection"""
        now = time.time()
        window_start = now - 1.0  # 1 second window
        
        pipe = self.redis.pipeline()
        pipe.zadd(key, {str(now): now})
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zcard(key)
        pipe.expire(key, 10)
        
        results = await pipe.execute()
        count = results[2]
        
        if count > limit:
            raise HTTPException(
                status_code=429,
                detail=f"Burst limit exceeded. Max {limit} requests/second"
            )

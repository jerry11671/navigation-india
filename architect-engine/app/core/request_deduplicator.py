"""
Distributed Request Deduplication System
Based on Content-Addressable Storage + Request Coalescing

Prevents duplicate expensive operations when multiple clients
request the same data simultaneously.
"""

import asyncio
import hashlib
import json
import time
from typing import Any, Callable, Optional
import redis


class RequestDeduplicator:
    """
    Deduplicates concurrent requests using distributed locks
    
    Theory: Content-addressable storage
    - Hash request parameters to create unique key
    - First request acquires lock and generates result
    - Concurrent requests wait for first to complete
    - All requests return same result
    
    Benefits:
    - Single execution for N concurrent requests
    - 90%+ compute reduction during traffic spikes
    - Distributed-safe (works across multiple servers)
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.default_ttl = 300  # 5 minutes
        self.lock_timeout = 60  # 60 seconds max wait

    def _generate_request_key(self, operation_name: str, params: dict) -> str:
        """
        Generate content-addressable key for request
        
        Same params → Same key → Deduplicated
        """
        # Sort params for consistent hashing
        params_str = json.dumps(params, sort_keys=True)
        params_hash = hashlib.sha256(params_str.encode()).hexdigest()[:16]
        
        return f"request:{operation_name}:{params_hash}"

    async def execute_deduplicated(
        self,
        operation_name: str,
        params: dict,
        generator: Callable,
        ttl: int = None,
    ) -> Any:
        """
        Execute operation with deduplication
        
        Args:
            operation_name: Name of operation (e.g., "cfo_daily_report")
            params: Request parameters (e.g., {"date": "2026-01-16"})
            generator: Async function that generates result
            ttl: Cache TTL in seconds
        
        Returns: Result (either from cache or newly generated)
        """
        request_key = self._generate_request_key(operation_name, params)
        result_key = f"result:{request_key}"
        lock_key = f"lock:{request_key}"
        
        ttl = ttl or self.default_ttl
        
        # Check if result already cached
        cached_result = self.redis.get(result_key)
        if cached_result:
            print(f"📦 Deduplicator: Returning cached result for {operation_name}")
            return json.loads(cached_result)
        
        # Try to acquire lock (first request wins)
        lock_acquired = self.redis.set(lock_key, "1", nx=True, ex=self.lock_timeout)
        
        if lock_acquired:
            # First request - generate result
            print(f"🔨 Deduplicator: Generating result for {operation_name} (first request)")
            
            try:
                result = await generator()
                
                # Cache result
                self.redis.setex(result_key, ttl, json.dumps(result))
                
                # Release lock
                self.redis.delete(lock_key)
                
                print(f"✅ Deduplicator: Result cached for {operation_name}")
                return result
                
            except Exception as e:
                # Release lock on error
                self.redis.delete(lock_key)
                raise
        
        else:
            # Concurrent request - wait for first to complete
            print(f"⏳ Deduplicator: Waiting for in-progress request ({operation_name})")
            
            # Poll for result (max 60 seconds)
            for attempt in range(60):
                await asyncio.sleep(1)
                
                result = self.redis.get(result_key)
                if result:
                    print(f"📦 Deduplicator: Received result from first request")
                    return json.loads(result)
                
                # Check if lock still exists
                if not self.redis.exists(lock_key):
                    # Lock released but no result - first request failed
                    print(f"⚠️ Deduplicator: First request failed, retrying as new first request")
                    return await self.execute_deduplicated(operation_name, params, generator, ttl)
            
            # Timeout - generate anyway
            print(f"⏱️ Deduplicator: Timeout waiting, generating result anyway")
            return await generator()

    def invalidate(self, operation_name: str, params: dict):
        """Invalidate cached result"""
        request_key = self._generate_request_key(operation_name, params)
        result_key = f"result:{request_key}"
        self.redis.delete(result_key)
        print(f"🗑️ Deduplicator: Invalidated cache for {operation_name}")

    def get_stats(self) -> dict:
        """Get deduplication statistics"""
        # Count active locks (in-progress requests)
        lock_keys = self.redis.keys("lock:request:*")
        result_keys = self.redis.keys("result:request:*")
        
        return {
            "in_progress_requests": len(lock_keys),
            "cached_results": len(result_keys),
        }


# Global singleton
_request_deduplicator: Optional[RequestDeduplicator] = None


def get_request_deduplicator(redis_client: redis.Redis) -> RequestDeduplicator:
    """Get or create request deduplicator singleton"""
    global _request_deduplicator
    if _request_deduplicator is None:
        _request_deduplicator = RequestDeduplicator(redis_client)
    return _request_deduplicator

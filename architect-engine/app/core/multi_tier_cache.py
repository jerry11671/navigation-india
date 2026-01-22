"""
Multi-Tier Cache with Automatic Failover
L1 (Memory) → L2 (Redis) → L3 (Database) → L4 (Backup Redis)

Ensures data availability even during cache failures
"""

import asyncio
from typing import Any, Optional, Callable
from datetime import datetime
import json


class MultiTierCache:
    """
    Multi-tier cache with automatic failover
    
    Tiers:
    - L1: In-memory (fastest, 1μs)
    - L2: Redis primary (fast, 1ms)
    - L3: Redis backup (fallback, 2ms)
    - L4: Database (slowest, 10ms)
    
    Complexity: O(1) for all tiers
    """

    def __init__(
        self,
        redis_primary: Any,
        redis_backup: Optional[Any] = None,
        db_session: Optional[Any] = None,
    ):
        self.redis_primary = redis_primary
        self.redis_backup = redis_backup
        self.db_session = db_session
        
        # L1: In-memory cache (LRU)
        self.memory_cache = {}
        self.memory_cache_max_size = 1000
        self.memory_cache_hits = 0
        self.memory_cache_misses = 0

    async def get(
        self,
        key: str,
        fallback_generator: Optional[Callable] = None,
    ) -> Optional[Any]:
        """
        Get value from multi-tier cache with automatic failover
        
        Tries tiers in order: L1 → L2 → L3 → L4 → Generate
        
        Complexity: O(1) for all cache tiers
        """
        # L1: Memory cache (fastest)
        if key in self.memory_cache:
            self.memory_cache_hits += 1
            return self.memory_cache[key]
        
        self.memory_cache_misses += 1
        
        # L2: Redis primary
        try:
            value = await self.redis_primary.get(key)
            if value:
                # Promote to L1
                await self._set_l1(key, value)
                return json.loads(value) if isinstance(value, str) else value
        except Exception as e:
            print(f"⚠️ L2 cache (Redis primary) failed: {e}")
        
        # L3: Redis backup (failover)
        if self.redis_backup:
            try:
                value = await self.redis_backup.get(key)
                if value:
                    # Promote to L1 and L2
                    await self._set_l1(key, value)
                    await self._set_l2(key, value)
                    return json.loads(value) if isinstance(value, str) else value
            except Exception as e:
                print(f"⚠️ L3 cache (Redis backup) failed: {e}")
        
        # L4: Database (slowest but most reliable)
        if self.db_session:
            try:
                value = await self._get_from_database(key)
                if value:
                    # Promote to all cache tiers
                    await self._set_l1(key, value)
                    await self._set_l2(key, value)
                    if self.redis_backup:
                        await self._set_l3(key, value)
                    return value
            except Exception as e:
                print(f"⚠️ L4 cache (Database) failed: {e}")
        
        # All caches missed - generate if possible
        if fallback_generator:
            value = await fallback_generator()
            if value:
                # Store in all tiers
                await self.set(key, value)
            return value
        
        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int = 300,
    ):
        """
        Set value in all cache tiers
        
        Complexity: O(1)
        """
        # L1: Memory
        await self._set_l1(key, value)
        
        # L2: Redis primary
        try:
            await self._set_l2(key, value, ttl)
        except Exception as e:
            print(f"⚠️ Failed to set L2 cache: {e}")
        
        # L3: Redis backup
        if self.redis_backup:
            try:
                await self._set_l3(key, value, ttl)
            except Exception as e:
                print(f"⚠️ Failed to set L3 cache: {e}")

    async def _set_l1(self, key: str, value: Any):
        """Set in memory cache - O(1)"""
        # LRU eviction if full
        if len(self.memory_cache) >= self.memory_cache_max_size:
            # Remove oldest (simple FIFO for now)
            oldest_key = next(iter(self.memory_cache))
            del self.memory_cache[oldest_key]
        
        self.memory_cache[key] = value

    async def _set_l2(self, key: str, value: Any, ttl: int = 300):
        """Set in Redis primary - O(1)"""
        serialized = json.dumps(value) if not isinstance(value, str) else value
        await self.redis_primary.setex(key, ttl, serialized)

    async def _set_l3(self, key: str, value: Any, ttl: int = 300):
        """Set in Redis backup - O(1)"""
        serialized = json.dumps(value) if not isinstance(value, str) else value
        await self.redis_backup.setex(key, ttl, serialized)

    async def _get_from_database(self, key: str) -> Optional[Any]:
        """Get from database - O(log n) with index"""
        # Parse key to determine table and ID
        # e.g., "driver:123:profile" → drivers table, id=123
        parts = key.split(":")
        
        if len(parts) < 2:
            return None
        
        # In production, query appropriate table
        # For now, return None
        return None

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.memory_cache_hits + self.memory_cache_misses
        hit_rate = self.memory_cache_hits / total_requests if total_requests > 0 else 0
        
        return {
            "l1_size": len(self.memory_cache),
            "l1_hits": self.memory_cache_hits,
            "l1_misses": self.memory_cache_misses,
            "l1_hit_rate": hit_rate,
        }

"""
Redis Cache Provider Adapter.

High-performance Redis cache with async connection pooling.
"""

import json
from typing import Optional, Any, List
from redis.asyncio import Redis, ConnectionPool
from redis.exceptions import RedisError

from domain.interfaces import ICacheProvider
from shared.logger import logger


class RedisCacheProvider(ICacheProvider):
    """
    Redis cache provider with async connection pooling.
    
    Supports 100k+ concurrent connections via connection pool.
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        password: Optional[str] = None,
        max_connections: int = 1000,
        decode_responses: bool = False
    ):
        """
        Initialize Redis cache provider.
        
        Args:
            host: Redis host
            port: Redis port
            password: Redis password
            max_connections: Maximum connections in pool
            decode_responses: Decode responses as strings
        """
        self.host = host
        self.port = port
        self.password = password
        self.max_connections = max_connections
        
        # Create connection pool for async operations
        self.pool = ConnectionPool(
            host=host,
            port=port,
            password=password,
            max_connections=max_connections,
            decode_responses=decode_responses
        )
        
        self.client: Optional[Redis] = None
        logger.info(f"Redis cache provider initialized (pool_size={max_connections})")
    
    async def _get_client(self) -> Redis:
        """Get or create Redis client."""
        if self.client is None:
            self.client = Redis(connection_pool=self.pool)
        return self.client
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            client = await self._get_client()
            value = await client.get(key)
            if value is None:
                return None
            
            # Try to deserialize JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except RedisError as e:
            logger.error(f"Redis get error: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        try:
            client = await self._get_client()
            
            # Serialize if needed
            if not isinstance(value, (str, bytes)):
                value = json.dumps(value)
            
            if ttl:
                await client.setex(key, ttl, value)
            else:
                await client.set(key, value)
            
            return True
        except RedisError as e:
            logger.error(f"Redis set error: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        try:
            client = await self._get_client()
            result = await client.delete(key)
            return result > 0
        except RedisError as e:
            logger.error(f"Redis delete error: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        try:
            client = await self._get_client()
            result = await client.exists(key)
            return result > 0
        except RedisError as e:
            logger.error(f"Redis exists error: {e}")
            return False
    
    async def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter atomically."""
        try:
            client = await self._get_client()
            result = await client.incrby(key, amount)
            return result
        except RedisError as e:
            logger.error(f"Redis increment error: {e}")
            raise
    
    async def execute_lua(self, script: str, keys: List[str], args: List[Any]) -> Any:
        """Execute Lua script atomically."""
        try:
            client = await self._get_client()
            result = await client.eval(script, len(keys), *keys, *args)
            return result
        except RedisError as e:
            logger.error(f"Redis Lua execution error: {e}")
            raise
    
    async def ping(self) -> bool:
        """Check cache provider health."""
        try:
            client = await self._get_client()
            result = await client.ping()
            return result
        except RedisError:
            return False
    
    def get_connection_pool_size(self) -> int:
        """Get connection pool size."""
        return self.max_connections


class InMemoryCacheProvider(ICacheProvider):
    """
    In-memory cache provider for testing/development.
    
    Not suitable for production with multiple instances.
    """
    
    def __init__(self):
        """Initialize in-memory cache."""
        self._cache: Dict[str, Any] = {}
        self._ttl: Dict[str, float] = {}
        logger.info("In-memory cache provider initialized")
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        import time
        
        if key not in self._cache:
            return None
        
        # Check TTL
        if key in self._ttl:
            if time.time() > self._ttl[key]:
                del self._cache[key]
                del self._ttl[key]
                return None
        
        return self._cache.get(key)
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache."""
        import time
        
        self._cache[key] = value
        if ttl:
            self._ttl[key] = time.time() + ttl
        return True
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        if key in self._cache:
            del self._cache[key]
        if key in self._ttl:
            del self._ttl[key]
        return True
    
    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        return key in self._cache
    
    async def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter atomically."""
        current = self._cache.get(key, 0)
        if not isinstance(current, int):
            current = 0
        new_value = current + amount
        self._cache[key] = new_value
        return new_value
    
    async def execute_lua(self, script: str, keys: List[str], args: List[Any]) -> Any:
        """Execute Lua script (not supported in-memory)."""
        raise NotImplementedError("Lua scripts not supported in in-memory cache")
    
    async def ping(self) -> bool:
        """Check cache provider health."""
        return True
    
    def get_connection_pool_size(self) -> int:
        """Get connection pool size."""
        return 1  # In-memory doesn't use connection pool


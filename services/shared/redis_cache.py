"""
Shared Redis Caching Module for All Services
Provides unified caching with monitoring and error handling
"""

import redis
import json
import os
from typing import Any, Optional, Callable
from functools import wraps
from loguru import logger
from prometheus_client import Counter, Histogram

# Metrics
cache_hits = Counter('cache_hits_total', 'Total cache hits', ['service'])
cache_misses = Counter('cache_misses_total', 'Total cache misses', ['service'])
cache_errors = Counter('cache_errors_total', 'Total cache errors', ['service'])
cache_operation_duration = Histogram('cache_operation_seconds', 'Cache operation duration', ['operation'])

class RedisCache:
    """
    Unified Redis cache with monitoring and error handling
    """
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.redis_client = None
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize Redis connection with connection pooling"""
        try:
            pool = redis.ConnectionPool(
                host=os.getenv('REDIS_HOST', 'redis'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                db=int(os.getenv('REDIS_DB', 0)),
                max_connections=50,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5,
                retry_on_timeout=True
            )
            self.redis_client = redis.Redis(connection_pool=pool)
            self.redis_client.ping()
            logger.info(f"✓ Redis connected for {self.service_name}")
        except Exception as e:
            logger.error(f"Redis connection failed for {self.service_name}: {e}")
            self.redis_client = None
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.redis_client:
            return None
        
        try:
            with cache_operation_duration.labels(operation='get').time():
                value = self.redis_client.get(key)
                
            if value:
                cache_hits.labels(service=self.service_name).inc()
                return json.loads(value)
            else:
                cache_misses.labels(service=self.service_name).inc()
                return None
                
        except Exception as e:
            cache_errors.labels(service=self.service_name).inc()
            logger.error(f"Cache get error: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set value in cache with TTL"""
        if not self.redis_client:
            return False
        
        try:
            with cache_operation_duration.labels(operation='set').time():
                serialized = json.dumps(value)
                self.redis_client.setex(key, ttl, serialized)
            return True
        except Exception as e:
            cache_errors.labels(service=self.service_name).inc()
            logger.error(f"Cache set error: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.redis_client:
            return False
        
        try:
            with cache_operation_duration.labels(operation='delete').time():
                self.redis_client.delete(key)
            return True
        except Exception as e:
            cache_errors.labels(service=self.service_name).inc()
            logger.error(f"Cache delete error: {e}")
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern"""
        if not self.redis_client:
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            cache_errors.labels(service=self.service_name).inc()
            logger.error(f"Cache clear error: {e}")
            return 0
    
    def health_check(self) -> bool:
        """Check if Redis is healthy"""
        if not self.redis_client:
            return False
        
        try:
            self.redis_client.ping()
            return True
        except:
            return False

def cached(ttl: int = 3600, key_prefix: str = ""):
    """
    Decorator for caching function results
    
    Usage:
        @cached(ttl=1800, key_prefix="user")
        async def get_user(user_id: str):
            return await db.fetch_user(user_id)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get service name from environment or use function module
            service_name = os.getenv('SERVICE_NAME', func.__module__.split('.')[0])
            cache = RedisCache(service_name)
            
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit: {cache_key}")
                return cached_value
            
            # Cache miss - execute function
            logger.debug(f"Cache miss: {cache_key}")
            result = await func(*args, **kwargs)
            
            # Store in cache
            cache.set(cache_key, result, ttl)
            
            return result
        return wrapper
    return decorator

# Singleton instance for each service
_cache_instances = {}

def get_cache(service_name: str) -> RedisCache:
    """Get or create cache instance for service"""
    if service_name not in _cache_instances:
        _cache_instances[service_name] = RedisCache(service_name)
    return _cache_instances[service_name]

"""
High-Performance Redis Connection Pool Manager

Implements:
- Connection pooling with health monitoring
- Circuit breaker pattern
- Automatic failover
- Connection multiplexing
"""

import asyncio
import time
from collections import deque
from typing import Any, Dict, Optional
import redis
from redis import ConnectionPool


class CircuitState:
    CLOSED = "CLOSED"  # Normal operation
    OPEN = "OPEN"  # Too many failures, stop trying
    HALF_OPEN = "HALF_OPEN"  # Testing if service recovered


class RedisPoolManager:
    """
    Manages Redis connection pool with circuit breaker
    
    Features:
    - Connection pooling (reuse connections)
    - Health monitoring (ping every 30s)
    - Circuit breaker (stop calling if repeatedly failing)
    - Automatic recovery
    - Metrics tracking
    """

    def __init__(
        self,
        redis_url: str,
        max_connections: int = 100,
        health_check_interval: int = 30,
        circuit_failure_threshold: int = 5,
        circuit_timeout: int = 60,
    ):
        self.redis_url = redis_url
        self.max_connections = max_connections
        self.health_check_interval = health_check_interval
        
        # Circuit breaker settings
        self.circuit_failure_threshold = circuit_failure_threshold
        self.circuit_timeout = circuit_timeout
        self.circuit_state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = 0
        self.failure_history: deque = deque(maxlen=100)
        
        # Connection pool
        self._pool: Optional[ConnectionPool] = None
        self._initialize_pool()

    def _initialize_pool(self):
        """Initialize Redis connection pool"""
        try:
            self._pool = ConnectionPool.from_url(
                self.redis_url,
                max_connections=self.max_connections,
                decode_responses=True,
                socket_keepalive=True,
                socket_keepalive_options={},
                health_check_interval=self.health_check_interval,
                retry_on_timeout=True,
                retry_on_error=[redis.exceptions.ConnectionError],
            )
            print(f"✅ RedisPoolManager: Connection pool initialized ({self.max_connections} max connections)")
        except Exception as e:
            print(f"❌ RedisPoolManager: Failed to initialize pool: {e}")
            raise

    def get_connection(self) -> Optional[redis.Redis]:
        """
        Get Redis connection from pool with circuit breaker
        
        Returns: Redis client or None if circuit is open
        """
        # Check circuit breaker
        if self.circuit_state == CircuitState.OPEN:
            # Check if timeout elapsed
            if time.time() - self.last_failure_time > self.circuit_timeout:
                print("🔄 RedisPoolManager: Circuit breaker entering HALF_OPEN state")
                self.circuit_state = CircuitState.HALF_OPEN
            else:
                print("⛔ RedisPoolManager: Circuit breaker OPEN, rejecting request")
                return None
        
        try:
            client = redis.Redis(connection_pool=self._pool)
            
            # Test connection
            client.ping()
            
            # Success - reset circuit breaker if in HALF_OPEN
            if self.circuit_state == CircuitState.HALF_OPEN:
                print("✅ RedisPoolManager: Circuit breaker CLOSED (service recovered)")
                self.circuit_state = CircuitState.CLOSED
                self.failure_count = 0
            
            return client
            
        except Exception as e:
            self._record_failure(e)
            
            # Check if should open circuit
            if self.failure_count >= self.circuit_failure_threshold:
                self.circuit_state = CircuitState.OPEN
                self.last_failure_time = time.time()
                print(f"🚨 RedisPoolManager: Circuit breaker OPEN after {self.failure_count} failures")
            
            return None

    def _record_failure(self, exception: Exception):
        """Record connection failure"""
        self.failure_count += 1
        self.failure_history.append({
            "timestamp": time.time(),
            "exception": str(exception),
            "failure_count": self.failure_count,
        })
        print(f"⚠️ RedisPoolManager: Connection failure #{self.failure_count}: {exception}")

    def get_metrics(self) -> Dict[str, Any]:
        """Get connection pool metrics"""
        if not self._pool:
            return {"status": "NOT_INITIALIZED"}
        
        return {
            "circuit_state": self.circuit_state,
            "failure_count": self.failure_count,
            "max_connections": self.max_connections,
            "recent_failures": list(self.failure_history)[-5:],
        }

    def close(self):
        """Close connection pool"""
        if self._pool:
            self._pool.disconnect()
            print("🔒 RedisPoolManager: Connection pool closed")


# Global singleton instance
_redis_pool_manager: Optional[RedisPoolManager] = None


def get_redis_pool_manager(redis_url: str) -> RedisPoolManager:
    """Get or create Redis pool manager singleton"""
    global _redis_pool_manager
    if _redis_pool_manager is None:
        _redis_pool_manager = RedisPoolManager(redis_url)
    return _redis_pool_manager

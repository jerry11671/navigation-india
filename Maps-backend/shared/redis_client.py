"""
Singleton Redis connection factory with retry logic.

Automatically detects Docker environment and connects to the appropriate Redis host.
"""

import os
import socket
import time
from typing import Optional
import redis
from redis import Redis
from redis.connection import ConnectionPool
from redis.exceptions import ConnectionError, TimeoutError

from shared.logger import logger


class RedisClient:
    """
    Singleton Redis client with automatic connection retry logic and connection pooling.
    
    Detects Docker environment and connects to 'Maps-redis' service name
    when inside Docker, or 'localhost' when running locally.
    Uses ConnectionPool for high-concurrency efficiency.
    """
    
    _instance: Optional['RedisClient'] = None
    _client: Optional[Redis] = None
    _pool: Optional[ConnectionPool] = None
    _resolved_host: Optional[str] = None
    
    def __new__(cls) -> 'RedisClient':
        """Ensure only one instance exists (singleton pattern)."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self) -> None:
        """Initialize Redis connection if not already connected."""
        if self._client is None:
            self._connect()
    
    def _get_redis_host(self) -> str:
        """
        Determine Redis host based on environment.
        
        Returns:
            Redis hostname (Maps-redis in Docker, localhost otherwise)
        """
        # Check if explicitly set via environment variable
        redis_host = os.getenv("REDIS_HOST")
        if redis_host:
            return redis_host
        
        # Detect Docker environment
        # In Docker Compose, the service name 'Maps-redis' is resolvable
        # We check if we're in Docker by looking for common indicators
        if os.path.exists("/.dockerenv") or os.getenv("DOCKER_CONTAINER"):
            return "Maps-redis"
        
        return "localhost"
    
    def _get_redis_port(self) -> int:
        """
        Get Redis port from environment or default to 6379.
        
        Returns:
            Redis port number
        """
        return int(os.getenv("REDIS_PORT", "6379"))

    def _get_redis_db(self) -> int:
        redis_db = os.getenv("REDIS_DB")
        if redis_db is not None and str(redis_db).strip():
            try:
                return int(redis_db)
            except Exception:
                return 0
        return 0
    
    def _get_redis_username(self) -> Optional[str]:
        """
        Get Redis username from environment.
        
        Returns:
            Redis username or None
        """
        return os.getenv("REDIS_USERNAME")
    
    def _get_redis_password(self) -> Optional[str]:
        """
        Get Redis password from environment.
        
        Returns:
            Redis password or None
        """
        return os.getenv("REDIS_PASSWORD")
    
    def _connect(self, max_retries: int = 5, retry_delay: float = 2.0) -> None:
        """
        Establish Redis connection with retry logic.
        
        Args:
            max_retries: Maximum number of connection attempts
            retry_delay: Delay between retry attempts in seconds
            
        Raises:
            ConnectionError: If connection fails after all retries
        """
        # Allow ops to bound worst-case connection time.
        # Defaults are tuned to stay under 30 seconds even with transient DNS/connection failures.
        max_retries = int(os.getenv("REDIS_MAX_RETRIES", str(max_retries)))
        retry_delay = float(os.getenv("REDIS_RETRY_DELAY", str(retry_delay)))
        socket_connect_timeout = float(os.getenv("REDIS_SOCKET_CONNECT_TIMEOUT", "2"))
        socket_timeout = float(os.getenv("REDIS_SOCKET_TIMEOUT", "2"))

        host = self._get_redis_host()
        resolved_host = host
        try:
            socket.inet_aton(host)
            is_ip = True
        except OSError:
            is_ip = False

        if not is_ip:
            try:
                resolved_host = socket.gethostbyname(host)
                self._resolved_host = resolved_host
            except Exception:
                if self._resolved_host:
                    resolved_host = self._resolved_host
        port = self._get_redis_port()
        db = self._get_redis_db()
        
        logger.info(f"Connecting to Redis at {host}:{port}")
        
        username = self._get_redis_username()
        password = self._get_redis_password()
        
        for attempt in range(1, max_retries + 1):
            try:
                # Build connection parameters
                connection_params = {
                    "host": resolved_host,
                    "port": port,
                    "db": db,
                    "decode_responses": True,
                    "socket_connect_timeout": socket_connect_timeout,
                    "socket_timeout": socket_timeout,
                    "retry_on_timeout": True,
                    "health_check_interval": 30,
                    "max_connections": 50  # Connection pool size
                }
                
                # Add authentication if provided
                if username:
                    connection_params["username"] = username
                if password:
                    connection_params["password"] = password
                
                # Create connection pool for high concurrency
                self._pool = ConnectionPool(**connection_params)
                
                # Create Redis client using the pool
                self._client = Redis(connection_pool=self._pool)
                
                # Test connection
                self._client.ping()
                logger.info(f"Successfully connected to Redis with connection pool (attempt {attempt})")
                return
                
            except (ConnectionError, TimeoutError) as e:
                if attempt < max_retries:
                    logger.warning(
                        f"Redis connection attempt {attempt}/{max_retries} failed: {e}. "
                        f"Retrying in {retry_delay}s..."
                    )
                    time.sleep(retry_delay)
                else:
                    logger.error(f"Failed to connect to Redis after {max_retries} attempts")
                    raise ConnectionError(
                        f"Unable to connect to Redis at {host}:{port} after {max_retries} attempts"
                    ) from e
            except Exception as e:
                logger.error(f"Unexpected error connecting to Redis: {e}")
                raise
    
    def get_client(self) -> Redis:
        """
        Get the Redis client instance.
        
        Returns:
            Redis client instance
            
        Raises:
            ConnectionError: If client is not connected
        """
        if self._client is None:
            self._connect()
        
        # Verify connection is still alive
        try:
            self._client.ping()
        except (ConnectionError, TimeoutError):
            logger.warning("Redis connection lost, reconnecting...")
            self._connect()
        
        return self._client
    
    def close(self) -> None:
        """Close the Redis connection and pool."""
        if self._client:
            self._client.close()
            self._client = None
        if self._pool:
            self._pool.disconnect()
            self._pool = None
        logger.info("Redis connection and pool closed")
    
    def get_pool(self) -> Optional[ConnectionPool]:
        """
        Get the connection pool instance.
        
        Returns:
            Connection pool instance or None
        """
        return self._pool


# Global singleton instance (lazy initialization)
_redis_client: Optional[RedisClient] = None


def get_redis() -> Redis:
    """
    Get the singleton Redis client instance (lazy initialization).
    
    Returns:
        Redis client instance
    """
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client.get_client()


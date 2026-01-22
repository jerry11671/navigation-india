from __future__ import annotations

from typing import Optional

import redis

from app.core.config import AppConfig


class RedisConnectionManager:
    """
    Centralized Redis Connection Manager
    
    Prevents edge cases:
    - Connection pool exhaustion
    - Connection leaks
    - Duplicate connection logic across agents
    
    Provides:
    - Connection pooling (max 50 connections)
    - Automatic connection reuse
    - Graceful error handling
    """

    _instance: Optional['RedisConnectionManager'] = None
    _connection_pool: Optional[redis.ConnectionPool] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_connection(cls, *, config: Optional[AppConfig] = None) -> redis.Redis:
        """
        Get Redis connection from pool.
        
        Edge case handling:
        - Creates pool on first call
        - Reuses pool for subsequent calls
        - Max 50 connections to prevent exhaustion
        """
        if config is None:
            config = AppConfig.from_env()

        if not config.redis_url:
            raise ValueError("REDIS_URL not configured")

        if cls._connection_pool is None:
            cls._connection_pool = redis.ConnectionPool.from_url(
                config.redis_url,
                max_connections=50,
                socket_timeout=5,
                socket_connect_timeout=5,
                decode_responses=True,
                health_check_interval=30,
            )

        return redis.Redis(connection_pool=cls._connection_pool)

    @classmethod
    def close_all(cls) -> None:
        """
        Close all connections in pool.
        
        Call during shutdown.
        """
        if cls._connection_pool is not None:
            cls._connection_pool.disconnect()
            cls._connection_pool = None

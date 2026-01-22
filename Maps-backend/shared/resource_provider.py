"""
Resource Provider - Singleton Provider for resources (PostgreSQL, Redis, MinIO).

Each agent initializes its own connection pool from this factory to avoid resource contention.
"""

import os
import threading
from typing import Dict, Optional, Any
from contextlib import contextmanager
# from psycopg2 import pool  # Lazy loaded in methods

try:
    from redis import Redis, ConnectionPool
    from redis.exceptions import RedisError
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

# import psycopg2  # Lazy loaded in methods
# from psycopg2 import pool # Lazy loaded in methods

try:
    from minio import Minio
    MINIO_AVAILABLE = True
except ImportError:
    Minio = Any
    MINIO_AVAILABLE = False


class ResourceProvider:
    """
    Singleton Provider for resources with connection pooling.
    
    Each agent gets its own connection pool to avoid resource contention.
    Thread-safe singleton pattern.
    """
    
    _instance = None
    _lock = threading.Lock()
    _pools: Dict[str, Any] = {}
    _pool_locks: Dict[str, threading.Lock] = {}
    
    def __new__(cls):
        """Thread-safe singleton."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_redis_pool(
        self,
        service_name: str,
        host: Optional[str] = None,
        port: int = 6379,
        username: Optional[str] = None,
        password: Optional[str] = None,
        max_connections: int = 50,
        db: int = 0
    ) -> ConnectionPool:
        """
        Get or create Redis connection pool for a service.
        
        Each service gets its own pool to avoid contention.
        
        Args:
            service_name: Service identifier (e.g., 'matchmaker', 'treasurer')
            host: Redis host (defaults to REDIS_HOST env var)
            port: Redis port
            username: Redis username
            password: Redis password
            max_connections: Maximum connections in pool
            db: Redis database number
            
        Returns:
            Redis ConnectionPool instance
        """
        if not REDIS_AVAILABLE:
            raise ImportError("Redis package not available. Install redis package.")
        
        pool_key = f"redis:{service_name}"
        
        if pool_key not in self._pools:
            with self._lock:
                if pool_key not in self._pools:
                    host = host or os.getenv("REDIS_HOST", "Maps-redis")
                    username = username or os.getenv("REDIS_USERNAME", "")
                    password = password or os.getenv("REDIS_PASSWORD", "")
                    
                    pool = ConnectionPool(
                        host=host,
                        port=port,
                        username=username if username else None,
                        password=password if password else None,
                        db=db,
                        max_connections=max_connections,
                        decode_responses=False  # Keep binary for compatibility
                    )
                    
                    self._pools[pool_key] = pool
                    self._pool_locks[pool_key] = threading.Lock()
        
        return self._pools[pool_key]
    
    def get_redis_client(self, service_name: str, **kwargs) -> Redis:
        """
        Get Redis client from service-specific pool.
        
        Args:
            service_name: Service identifier
            **kwargs: Additional pool parameters
            
        Returns:
            Redis client instance
        """
        pool = self.get_redis_pool(service_name, **kwargs)
        return Redis(connection_pool=pool)
    
    def get_postgres_pool(
        self,
        service_name: str,
        dsn: Optional[str] = None,
        minconn: int = 1,
        maxconn: int = 20,
        db_key: str = "default",
        **kwargs
    ):
        """
        Get or create PostgreSQL connection pool for a service.
        
        Each service gets its own pool to avoid contention.
        
        Args:
            service_name: Service identifier (e.g., 'matchmaker', 'treasurer')
            dsn: PostgreSQL DSN (defaults to DATABASE_URL env var)
            minconn: Minimum connections in pool
            maxconn: Maximum connections in pool
            **kwargs: Additional pool parameters
            
        Returns:
            PostgreSQL ThreadedConnectionPool instance
        """
        try:
            import psycopg2
            from psycopg2 import pool
        except ImportError:
            raise ImportError("psycopg2 is not installed. Add it to requirements.txt if this agent needs Postgres.")

        pool_key = f"postgres:{db_key}:{service_name}"
        
        if pool_key not in self._pools:
            with self._lock:
                if pool_key not in self._pools:
                    if dsn is None:
                        if db_key == "identity":
                            dsn = os.getenv("IDENTITY_DB_URL")
                            if not dsn:
                                raise ValueError("IDENTITY_DB_URL is required for identity Postgres pool")
                        else:
                            dsn = os.getenv("DATABASE_URL", "postgresql+asyncpg://admin:admin_password@localhost:5432/project_atlas")

                    if dsn.startswith("postgresql+asyncpg://"):
                        dsn = dsn.replace("postgresql+asyncpg://", "postgresql://", 1)
                    
                    pool_instance = pool.ThreadedConnectionPool(
                        minconn=minconn,
                        maxconn=maxconn,
                        dsn=dsn,
                        **kwargs
                    )
                    
                    self._pools[pool_key] = pool_instance
                    self._pool_locks[pool_key] = threading.Lock()
        
        return self._pools[pool_key]
    
    @contextmanager
    def get_postgres_connection(self, service_name: str, **kwargs):
        """
        Get PostgreSQL connection from service-specific pool (context manager).
        
        Args:
            service_name: Service identifier
            **kwargs: Additional pool parameters
            
        Yields:
            PostgreSQL connection
        """
        pg_pool = self.get_postgres_pool(service_name, **kwargs)
        conn = pg_pool.getconn()
        try:
            yield conn
        finally:
            pg_pool.putconn(conn)
    
    def get_minio_client(
        self,
        service_name: str,
        endpoint: Optional[str] = None,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        secure: bool = False
    ) -> Minio:
        """
        Get or create MinIO client for a service.
        
        Args:
            service_name: Service identifier
            endpoint: MinIO endpoint
            access_key: MinIO access key
            secret_key: MinIO secret key
            secure: Use HTTPS
            
        Returns:
            MinIO client instance
        """
        if not MINIO_AVAILABLE:
            raise ImportError("MinIO package not available. Install minio package.")
        
        pool_key = f"minio:{service_name}"
        
        if pool_key not in self._pools:
            with self._lock:
                if pool_key not in self._pools:
                    endpoint = endpoint or os.getenv("STORAGE_ENDPOINT", "http://minio:9000")
                    access_key = access_key or os.getenv("STORAGE_ACCESS_KEY", "minioadmin")
                    secret_key = secret_key or os.getenv("STORAGE_SECRET_KEY", "minioadmin")
                    
                    client = Minio(
                        endpoint=endpoint.replace("http://", "").replace("https://", ""),
                        access_key=access_key,
                        secret_key=secret_key,
                        secure=secure
                    )
                    
                    self._pools[pool_key] = client
                    self._pool_locks[pool_key] = threading.Lock()
        
        return self._pools[pool_key]
    
    def close_all_pools(self):
        """Close all connection pools (for shutdown)."""
        with self._lock:
            for pool_key, pool_obj in self._pools.items():
                try:
                    if isinstance(pool_obj, ConnectionPool):
                        pool_obj.disconnect()
                    elif hasattr(pool_obj, 'closeall'):
                        pool_obj.closeall()
                except Exception as e:
                    print(f"Error closing pool {pool_key}: {e}")
            
            self._pools.clear()
            self._pool_locks.clear()


# Global singleton instance
_resource_provider = ResourceProvider()


def get_resource_provider() -> ResourceProvider:
    """Get global ResourceProvider singleton."""
    return _resource_provider

"""
Shared Database Connection Pooling for All Services
Optimized for maximum performance with monitoring
"""

import os
from sqlalchemy import create_engine, event
from sqlalchemy.pool import QueuePool, NullPool
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from loguru import logger
from prometheus_client import Gauge, Histogram
import time

# Metrics
db_connections_active = Gauge('db_connections_active', 'Active database connections', ['service'])
db_connections_idle = Gauge('db_connections_idle', 'Idle database connections', ['service'])
db_query_duration = Histogram('db_query_duration_seconds', 'Database query duration', ['service', 'operation'])

class DatabasePool:
    """
    Optimized database connection pool with monitoring
    """
    
    def __init__(self, service_name: str, database_url: str = None):
        self.service_name = service_name
        self.database_url = database_url or os.getenv('DATABASE_URL')
        self.engine = None
        self.SessionLocal = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """Initialize SQLAlchemy engine with optimized pooling"""
        try:
            self.engine = create_engine(
                self.database_url,
                
                # Optimized pooling
                poolclass=QueuePool,
                pool_size=20,              # Base connections
                max_overflow=10,           # Additional connections during peak
                pool_pre_ping=True,        # Verify connections before use
                pool_recycle=3600,         # Recycle connections after 1 hour
                pool_timeout=30,           # Timeout for getting connection
                
                # Performance settings
                echo=False,                # Disable SQL logging in production
                future=True,               # Use SQLAlchemy 2.0 style
                
                # Connection arguments
                connect_args={
                    "connect_timeout": 10,
                    "options": "-c statement_timeout=30000"  # 30 second query timeout
                }
            )
            
            # Add event listeners for monitoring
            event.listen(self.engine, 'connect', self._on_connect)
            event.listen(self.engine, 'checkout', self._on_checkout)
            event.listen(self.engine, 'checkin', self._on_checkin)
            
            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info(f"✓ Database pool initialized for {self.service_name}")
            
        except Exception as e:
            logger.error(f"Database pool initialization failed for {self.service_name}: {e}")
            raise
    
    def _on_connect(self, dbapi_conn, connection_record):
        """Called when new connection is created"""
        logger.debug(f"New database connection created for {self.service_name}")
    
    def _on_checkout(self, dbapi_conn, connection_record, connection_proxy):
        """Called when connection is retrieved from pool"""
        pool = self.engine.pool
        db_connections_active.labels(service=self.service_name).set(pool.size() - pool.overflow())
        db_connections_idle.labels(service=self.service_name).set(pool.size() - pool.checkedout())
    
    def _on_checkin(self, dbapi_conn, connection_record):
        """Called when connection is returned to pool"""
        pool = self.engine.pool
        db_connections_active.labels(service=self.service_name).set(pool.size() - pool.overflow())
        db_connections_idle.labels(service=self.service_name).set(pool.size() - pool.checkedout())
    
    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def health_check(self) -> bool:
        """Check if database is healthy"""
        try:
            with self.get_session() as session:
                session.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    def get_pool_status(self) -> dict:
        """Get current pool status"""
        pool = self.engine.pool
        return {
            "size": pool.size(),
            "checkedout": pool.checkedout(),
            "overflow": pool.overflow(),
            "idle": pool.size() - pool.checkedout()
        }

# Singleton instances for each service
_pool_instances = {}

def get_db_pool(service_name: str, database_url: str = None) -> DatabasePool:
    """Get or create database pool for service"""
    if service_name not in _pool_instances:
        _pool_instances[service_name] = DatabasePool(service_name, database_url)
    return _pool_instances[service_name]

def get_db_session(service_name: str):
    """Get database session for service"""
    pool = get_db_pool(service_name)
    return pool.get_session()

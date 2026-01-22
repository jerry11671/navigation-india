"""Nexus Package"""

import time
from collections import deque
from typing import Deque, Optional

import redis
from redis import ConnectionPool
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import text
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.context import shadow_mode_var
from app.core.errors import SystemDegradedError


class ConnectionManager:
    _instance: Optional["ConnectionManager"] = None

    def __new__(cls) -> "ConnectionManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_singleton()
        return cls._instance

    def _init_singleton(self) -> None:
        self._redis_pool: Optional[ConnectionPool] = None
        self._redis_client: Optional[redis.Redis] = None

        self._engine: Optional[AsyncEngine] = None
        self._shadow_engine: Optional[AsyncEngine] = None
        self._sessionmaker: Optional[async_sessionmaker[AsyncSession]] = None
        self._shadow_sessionmaker: Optional[async_sessionmaker[AsyncSession]] = None

        self._redis_failures: Deque[float] = deque(maxlen=20)

    def _record_redis_failure(self) -> None:
        now = time.time()
        self._redis_failures.append(now)
        cutoff = now - 10.0
        recent = [t for t in self._redis_failures if t >= cutoff]
        if len(recent) >= 3:
            raise SystemDegradedError("Redis degraded: 3 failures in 10s")

    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=0.2, min=0.2, max=2),
        retry=retry_if_exception(lambda e: not isinstance(e, SystemDegradedError)),
    )
    def get_redis_client(self) -> redis.Redis:
        try:
            if self._redis_client is not None:
                return self._redis_client

            self._redis_pool = ConnectionPool.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=50,
                health_check_interval=30,
            )
            self._redis_client = redis.Redis(connection_pool=self._redis_pool)
            self._redis_client.ping()
            return self._redis_client
        except Exception:
            self._redis_client = None
            self._redis_pool = None
            self._record_redis_failure()
            raise

    def _get_engine(self) -> AsyncEngine:
        if self._engine is None:
            self._engine = create_async_engine(
                self._to_async_url(settings.DB_URL),
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20,
            )
            self._sessionmaker = async_sessionmaker(self._engine, expire_on_commit=False)
        return self._engine

    def _get_shadow_engine(self) -> AsyncEngine:
        if self._shadow_engine is None:
            self._shadow_engine = create_async_engine(
                self._to_async_url(settings.SHADOW_DB_URL),
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20,
            )
            self._shadow_sessionmaker = async_sessionmaker(self._shadow_engine, expire_on_commit=False)
        return self._shadow_engine

    def _to_async_url(self, url: str) -> str:
        if url.startswith("postgresql+asyncpg://"):
            return url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    def get_db_sessionmaker(self) -> async_sessionmaker[AsyncSession]:
        self._get_engine()
        assert self._sessionmaker is not None
        return self._sessionmaker

    def get_shadow_db_sessionmaker(self) -> async_sessionmaker[AsyncSession]:
        self._get_shadow_engine()
        assert self._shadow_sessionmaker is not None
        return self._shadow_sessionmaker

    async def get_db_session(self) -> AsyncSession:
        if shadow_mode_var.get():
            return self.get_shadow_db_sessionmaker()()
        return self.get_db_sessionmaker()()

    async def get_shadow_db_session(self) -> AsyncSession:
        return self.get_shadow_db_sessionmaker()()

    def inbox_key(self) -> str:
        return settings.SHADOW_INBOX if shadow_mode_var.get() else settings.NEXUS_INBOX

    def verdict_prefix(self) -> str:
        return settings.SHADOW_VERDICT_PREFIX if shadow_mode_var.get() else settings.NEXUS_VERDICT_PREFIX

    async def check_health(self) -> None:
        redis_client = self.get_redis_client()
        try:
            redis_client.ping()
        except Exception:
            self._record_redis_failure()
            raise

        async with self.get_db_sessionmaker()() as session:
            await session.execute(text("SELECT 1"))

        async with self.get_shadow_db_sessionmaker()() as session:
            await session.execute(text("SELECT 1"))

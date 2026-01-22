"""
Database connection and session management
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
import logging

from app.core.config import config

logger = logging.getLogger(__name__)

# Create async engine
engine = create_async_engine(
    config.DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://'),
    poolclass=NullPool,
    echo=config.LOG_LEVEL == "DEBUG"
)

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Import Base from models
from app.models.database import Base


async def get_db() -> AsyncSession:
    """Dependency for getting database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings


async def _check_db() -> None:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        for attempt in range(1, 31):
            try:
                async with engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))
                return
            except Exception:
                if attempt >= 30:
                    raise
                await asyncio.sleep(1)
    finally:
        await engine.dispose()


def run() -> None:
    _ = settings.SUPPORT_ENCRYPTION_KEY
    asyncio.run(_check_db())


if __name__ == "__main__":
    run()

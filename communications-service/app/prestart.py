import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.redis import get_redis_client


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


async def _check_redis_best_effort() -> None:
    try:
        client = await get_redis_client()
        if client is None:
            return
        await client.ping()
    except Exception:
        return


async def _prestart() -> None:
    _ = settings.COMMS_FERNET_KEY
    _ = settings.NAVIGATE_JWT_SECRET
    _ = settings.FIREBASE_CREDENTIALS_JSON
    await _check_db()
    await _check_redis_best_effort()


def run() -> None:
    asyncio.run(_prestart())


if __name__ == "__main__":
    run()

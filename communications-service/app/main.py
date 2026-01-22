import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.core.redis import close_redis_client
from app.db.seeds.templates import seed_templates
from app.worker.stream_consumer import StreamConsumer


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with AsyncSessionLocal() as db:
            await seed_templates(db)
    except Exception:
        pass

    consumer = StreamConsumer()
    task = asyncio.create_task(consumer.run())
    app.state.stream_consumer = consumer
    app.state.stream_consumer_task = task
    try:
        yield
    finally:
        try:
            await consumer.stop()
        except Exception:
            pass

        try:
            await asyncio.wait_for(task, timeout=5.0)
        except asyncio.TimeoutError:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        except Exception:
            pass

        try:
            await close_redis_client()
        finally:
            await engine.dispose()


app = FastAPI(title="Communications Service", version="0.1.0", lifespan=lifespan)

_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
if not _origins:
    _origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import settings
from app.core.database import engine
from app.core.redis import close_redis_client, get_redis_client
from app.worker.panopticon_scanner import PanopticonScanner


@asynccontextmanager
async def lifespan(app: FastAPI):
    scanner = None
    task: asyncio.Task | None = None

    try:
        # Register with service registry
        if settings.ENABLE_SERVICE_REGISTRY and settings.REDIS_URL and settings.REDIS_URL.strip():
            from app.core.service_registry import register_service
            await register_service(
                redis_url=settings.REDIS_URL,
                psk=settings.NAVIGATE_PSK,
                service_name=settings.SERVICE_NAME,
                port=settings.SERVICE_PORT,
                version="0.1.0",
                metadata={"capabilities": ["tickets", "chat", "panopticon"]},
            )

        if settings.REDIS_URL and settings.REDIS_URL.strip():
            scanner = PanopticonScanner()
            task = asyncio.create_task(scanner.run())
            app.state.panopticon_scanner = scanner
            app.state.panopticon_scanner_task = task

        yield
    finally:
        if scanner is not None:
            try:
                await scanner.stop()
            except Exception:
                pass

        if task is not None:
            try:
                await asyncio.wait_for(task, timeout=5.0)
            except asyncio.TimeoutError:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
            except Exception:
                pass

        # Deregister from service registry
        if settings.ENABLE_SERVICE_REGISTRY and settings.REDIS_URL and settings.REDIS_URL.strip():
            from app.core.service_registry import deregister_service
            await deregister_service()

        try:
            await close_redis_client()
        finally:
            await engine.dispose()

app = FastAPI(title="Support Service", version="0.1.0", lifespan=lifespan)

_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
if _origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(api_router)


@app.get("/health")
async def health(response: Response) -> dict:
    version = app.version

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "error": "db_down", "version": version}

    if settings.REDIS_URL and settings.REDIS_URL.strip():
        try:
            client = await get_redis_client()
            if client is None:
                raise RuntimeError("redis_unavailable")
        except Exception:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return {"status": "degraded", "error": "redis_down", "version": version}
        redis_state = "up"
    else:
        redis_state = "disabled"

    response.status_code = status.HTTP_200_OK
    return {"status": "healthy", "db": "up", "redis": redis_state, "version": version}

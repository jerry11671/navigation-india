import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

import redis.asyncio as redis_async
from fastapi import FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi_limiter import FastAPILimiter
from loguru import logger
from pydantic import BaseModel
from sqlalchemy import text

from app.api.router import router as bid_router
from app.api.endpoints.simulation_test import router as simulation_router
from app.api.endpoints.simulation_dashboard import router as dashboard_router
from app.api.endpoints.realtime_city_dashboard import router as city_dashboard_router
from app.api.endpoints.live_simulation_api import router as live_sim_router
from app.api.endpoints.shared_rides import router as shared_rides_router
from app.api.endpoints.private_rides import router as private_rides_router
from app.api.endpoints.locations import router as locations_router
from app.api.endpoints.vehicle_types import router as vehicle_types_router
from app.api.endpoints.rides_v2 import router as rides_v2_router
from app.api.endpoints.unified_rides import router as unified_rides_router
from app.api.endpoints.admin_manage import router as admin_manage_router
from app.brain.live_simulation import get_simulation_engine, is_simulation_mode
from app.admin_auth import router as admin_auth_router
from app.auction import start_coliseum_loop
from app.chain.runtime import start_chain_runtime_loop
from app.chain.weaver import start_weaver_loop
from app.core.config import settings
from app.core.connections import ConnectionManager
from app.core.context import shadow_mode_var
from app.core.database import init_schema
from app.core.event_loop import process_request, start_nexus_loop
from app.core.logging_filter import PrivacyFilter
from app.core.rate_limit import rate_limit_callback
from app.core.security_headers import setup_security_middleware
from app.interfaces.websocket import router as websocket_router
from app.interfaces.websocket import start_live_negotiations_listener
from app.interfaces.websocket import start_visual_cortex_listener
from app.middleware.shadow_mode import ShadowModeMiddleware
from app.route_manager import router as route_manager_router
from app.sentinel import start_sentinel_watchtower_loop


manager = ConnectionManager()


class QuoteRequest(BaseModel):
    trace_id: Optional[str] = None
    inputs: Dict[str, Any]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_schema()

    logging.getLogger().addFilter(PrivacyFilter())

    # Register with service registry
    if settings.ENABLE_SERVICE_REGISTRY:
        from app.core.service_registry import register_service
        await register_service(
            redis_url=settings.REDIS_URL,
            psk=settings.NAVIGATE_PSK,
            service_name=settings.SERVICE_NAME,
            port=settings.SERVICE_PORT,
            version="1.0.0",
            metadata={"capabilities": ["bidding", "auction", "matching", "websocket"]},
        )

    limiter_redis = redis_async.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )
    await FastAPILimiter.init(limiter_redis, http_callback=rate_limit_callback)
 
    try:
        await manager.check_health()
    except Exception as e:
        logger.error(f"startup healthcheck failed (service will continue and retry via loops/health endpoint): {e}")

    stop_event = asyncio.Event()
    task = asyncio.create_task(start_nexus_loop(stop_event))
 
    ws_stop_event = asyncio.Event()
    ws_task = asyncio.create_task(start_live_negotiations_listener(ws_stop_event))

    sentinel_stop_event = asyncio.Event()
    sentinel_task = asyncio.create_task(start_sentinel_watchtower_loop(sentinel_stop_event))

    chain_stop_event = asyncio.Event()
    chain_task = asyncio.create_task(start_chain_runtime_loop(chain_stop_event))

    weaver_stop_event = asyncio.Event()
    weaver_task = asyncio.create_task(start_weaver_loop(weaver_stop_event))

    cortex_stop_event = asyncio.Event()
    cortex_task = asyncio.create_task(start_visual_cortex_listener(cortex_stop_event))

    coliseum_stop_event = asyncio.Event()
    coliseum_task = asyncio.create_task(start_coliseum_loop(coliseum_stop_event))

    # Start live simulation loop (only in dev/staging)
    sim_task = None
    if is_simulation_mode():
        sim_engine = get_simulation_engine()
        sim_task = asyncio.create_task(sim_engine.run_simulation_loop())
        logger.info("🚀 Live simulation loop started (DEV MODE)")

    logger.info("nexus-core started")
    yield
    stop_event.set()
    task.cancel()
    ws_stop_event.set()
    ws_task.cancel()

    sentinel_stop_event.set()
    sentinel_task.cancel()

    chain_stop_event.set()
    chain_task.cancel()

    weaver_stop_event.set()
    weaver_task.cancel()

    cortex_stop_event.set()
    cortex_task.cancel()

    coliseum_stop_event.set()
    coliseum_task.cancel()
    try:
        await task
    except Exception:
        pass

    try:
        await ws_task
    except Exception:
        pass

    try:
        await sentinel_task
    except Exception:
        pass

    try:
        await chain_task
    except Exception:
        pass

    try:
        await weaver_task
    except Exception:
        pass

    try:
        await cortex_task
    except Exception:
        pass

    try:
        await coliseum_task
    except Exception:
        pass

    # Stop simulation loop
    if sim_task:
        sim_engine = get_simulation_engine()
        sim_engine.stop()
        sim_task.cancel()
        try:
            await sim_task
        except Exception:
            pass
 
    await limiter_redis.close()

    # Deregister from service registry
    if settings.ENABLE_SERVICE_REGISTRY:
        from app.core.service_registry import deregister_service
        await deregister_service()


app = FastAPI(title="Nexus Core", version="0.1.0", lifespan=lifespan)
app.add_middleware(ShadowModeMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in (settings.CORS_ORIGINS or "").split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"] ,
    allow_headers=["*"],
)

setup_security_middleware(app)
 
app.include_router(route_manager_router)
app.include_router(admin_auth_router)
app.include_router(bid_router)
app.include_router(simulation_router, prefix="/simulation", tags=["simulation"])
app.include_router(dashboard_router, prefix="/simulation", tags=["simulation-dashboard"])
app.include_router(city_dashboard_router, prefix="/realtime", tags=["realtime-dashboard"])
app.include_router(live_sim_router, prefix="/live-sim", tags=["live-simulation"])
app.include_router(shared_rides_router, prefix="/api/v1", tags=["shared-rides"])
app.include_router(private_rides_router, prefix="/api/v1", tags=["private-rides"])
app.include_router(locations_router, prefix="/api/v1", tags=["locations"])
app.include_router(vehicle_types_router, prefix="/api/v1", tags=["vehicle-types"])
app.include_router(rides_v2_router, prefix="/api/v1", tags=["rides-v2"])
app.include_router(unified_rides_router, prefix="/api/v1", tags=["unified-rides"])
app.include_router(admin_manage_router, prefix="/api/v1", tags=["admin-manage"])
app.include_router(websocket_router, prefix="/ws")


@app.get("/health")
async def health(response: Response):
    version = app.version

    loop = asyncio.get_running_loop()
    try:
        await loop.run_in_executor(None, lambda: manager.get_redis_client().ping())
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "error": "redis_down", "version": version}

    try:
        async with manager.get_db_sessionmaker()() as session:
            await session.execute(text("SELECT 1"))
        async with manager.get_shadow_db_sessionmaker()() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "error": "db_down", "version": version}

    response.status_code = status.HTTP_200_OK
    return {"status": "healthy", "db": "up", "redis": "up", "version": version}


@app.get("/config")
async def config():
    return {
        "env": settings.ENV,
        "agent_timeout_ms": settings.AGENT_TIMEOUT_MS,
        "max_retries": settings.MAX_RETRIES,
    }


@app.post("/quote")
async def quote(req: QuoteRequest):
    trace_id = (req.trace_id or "").strip() or uuid.uuid4().hex[:16]
    payload = {"trace_id": trace_id, "inputs": req.inputs}
    return await process_request(payload, is_shadow=shadow_mode_var.get())

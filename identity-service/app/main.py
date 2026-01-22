from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage service lifecycle including registry registration."""
    if settings.ENABLE_SERVICE_REGISTRY:
        from app.core.service_registry import register_service, deregister_service
        await register_service(
            redis_url=settings.REDIS_URL,
            psk=settings.NAVIGATE_PSK,
            service_name=settings.SERVICE_NAME,
            port=settings.SERVICE_PORT,
            version="1.0.0",
            metadata={"capabilities": ["auth", "otp", "rbac"]},
        )
    yield
    if settings.ENABLE_SERVICE_REGISTRY:
        from app.core.service_registry import deregister_service
        await deregister_service()


app = FastAPI(title="Identity Service", version="1.0.0", lifespan=lifespan)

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

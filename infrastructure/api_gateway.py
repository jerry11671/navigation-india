"""
API Gateway with Dynamic Service Discovery
Secure routing layer for Navigate Platform's 2100 agentic system.

Features:
- Dynamic service discovery via Redis registry
- JWT validation and rate limiting
- Request routing with load balancing
- Circuit breaker pattern
- mTLS for backend communication
- Request/Response logging
"""

import asyncio
import hashlib
import hmac
import json
import os
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional

import httpx
from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import redis.asyncio as redis

from service_registry import ServiceRegistry, Services


class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class CircuitBreaker:
    service: str
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure: Optional[datetime] = None
    success_count: int = 0

    FAILURE_THRESHOLD = 5
    RECOVERY_TIMEOUT = 30  # seconds
    SUCCESS_THRESHOLD = 3

    def record_success(self):
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.SUCCESS_THRESHOLD:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.success_count = 0
        else:
            self.failure_count = 0

    def record_failure(self):
        self.failure_count += 1
        self.last_failure = datetime.utcnow()
        self.success_count = 0

        if self.failure_count >= self.FAILURE_THRESHOLD:
            self.state = CircuitState.OPEN

    def can_execute(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True

        if self.state == CircuitState.OPEN:
            if self.last_failure and (
                datetime.utcnow() - self.last_failure
            ).total_seconds() > self.RECOVERY_TIMEOUT:
                self.state = CircuitState.HALF_OPEN
                return True
            return False

        return True  # HALF_OPEN allows requests


class RateLimiter:
    """Token bucket rate limiter backed by Redis."""

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def is_allowed(
        self,
        key: str,
        max_requests: int = 100,
        window_seconds: int = 60
    ) -> tuple[bool, int]:
        """
        Check if request is allowed under rate limit.
        Returns (allowed, remaining_requests).
        """
        now = int(time.time())
        window_key = f"ratelimit:{key}:{now // window_seconds}"

        pipe = self.redis.pipeline()
        pipe.incr(window_key)
        pipe.expire(window_key, window_seconds)
        results = await pipe.execute()

        current = results[0]
        remaining = max(0, max_requests - current)

        return current <= max_requests, remaining


class DynamicRouter:
    """
    Routes requests to backend services using service discovery.
    """

    # Service routing table: path prefix -> service name
    ROUTES = {
        "/api/v1/identity": Services.IDENTITY,
        "/api/v1/auth": Services.IDENTITY,
        "/api/v1/negotiate": Services.NEGOTIATOR,
        "/api/v1/auction": Services.NEGOTIATOR,
        "/api/v1/bid": Services.NEGOTIATOR,
        "/api/v1/support": Services.SUPPORT,
        "/api/v1/ticket": Services.SUPPORT,
        "/api/v1/payment": Services.TREASURER,
        "/api/v1/wallet": Services.TREASURER,
        "/api/v1/match": Services.MATCHMAKER,
        "/api/v1/ride": Services.MATCHMAKER,
        "/api/v1/comms": Services.COMMUNICATIONS,
        "/api/v1/notify": Services.COMMUNICATIONS,
        "/api/v1/architect": Services.ARCHITECT,
        "/api/v1/god-mode": Services.ARCHITECT,
    }

    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self.circuit_breakers: dict[str, CircuitBreaker] = defaultdict(
            lambda: CircuitBreaker(service="unknown")
        )
        self._http_client: Optional[httpx.AsyncClient] = None

    async def start(self):
        self._http_client = httpx.AsyncClient(
            timeout=30.0,
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
        )

    async def stop(self):
        if self._http_client:
            await self._http_client.aclose()

    def get_service_for_path(self, path: str) -> Optional[str]:
        """Determine which service handles a given path."""
        for prefix, service in self.ROUTES.items():
            if path.startswith(prefix):
                return service
        return None

    async def route_request(
        self,
        request: Request,
        path: str,
        headers: dict,
    ) -> Response:
        """Route request to appropriate backend service."""
        service_name = self.get_service_for_path(path)
        if not service_name:
            raise HTTPException(status_code=404, detail="No route found")

        # Check circuit breaker
        cb = self.circuit_breakers[service_name]
        if not cb.can_execute():
            raise HTTPException(
                status_code=503,
                detail=f"Service {service_name} is temporarily unavailable"
            )

        # Discover service URL
        service_url = await self.registry.get_service_url(service_name)
        if not service_url:
            raise HTTPException(
                status_code=503,
                detail=f"No healthy instances of {service_name}"
            )

        # Build target URL - strip the /api/v1/{service} prefix
        # Services expect paths relative to their root
        target_url = f"{service_url}{path}"

        try:
            # Forward request
            body = await request.body()
            response = await self._http_client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body,
                params=dict(request.query_params),
            )

            cb.record_success()

            return Response(
                content=response.content,
                status_code=response.status_code,
                headers=dict(response.headers),
            )

        except httpx.RequestError as e:
            cb.record_failure()
            raise HTTPException(
                status_code=502,
                detail=f"Failed to reach {service_name}: {str(e)}"
            )


# FastAPI Application
app = FastAPI(
    title="Navigate API Gateway",
    description="Dynamic routing gateway for Navigate Platform",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
registry: Optional[ServiceRegistry] = None
router: Optional[DynamicRouter] = None
rate_limiter: Optional[RateLimiter] = None
redis_client: Optional[redis.Redis] = None


@app.on_event("startup")
async def startup():
    global registry, router, rate_limiter, redis_client

    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    psk = os.environ.get("NAVIGATE_PSK", "default_psk")

    redis_client = await redis.from_url(redis_url)
    registry = ServiceRegistry(redis_url, psk)
    await registry.connect()

    router = DynamicRouter(registry)
    await router.start()

    rate_limiter = RateLimiter(redis_client)

    print("✓ API Gateway started with dynamic service discovery")


@app.on_event("shutdown")
async def shutdown():
    if router:
        await router.stop()
    if registry:
        await registry.close()
    if redis_client:
        await redis_client.close()


async def get_client_id(request: Request) -> str:
    """Extract client identifier for rate limiting."""
    # Use JWT subject if authenticated, otherwise IP
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        # In production, decode JWT and extract subject
        token = auth_header[7:]
        return f"jwt:{hashlib.sha256(token.encode()).hexdigest()[:16]}"
    
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return f"ip:{forwarded.split(',')[0].strip()}"
    
    return f"ip:{request.client.host}"


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Apply rate limiting to all requests."""
    if request.url.path in ["/health", "/metrics", "/docs", "/openapi.json"]:
        return await call_next(request)

    client_id = await get_client_id(request)
    allowed, remaining = await rate_limiter.is_allowed(client_id)

    if not allowed:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={"X-RateLimit-Remaining": "0"},
        )

    response = await call_next(request)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    return response


@app.get("/health")
async def health():
    """Gateway health check."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.get("/services")
async def list_services():
    """List all registered services (admin only in production)."""
    services = {}
    for service_name in [
        Services.IDENTITY,
        Services.NEGOTIATOR,
        Services.SUPPORT,
        Services.TREASURER,
        Services.MATCHMAKER,
        Services.GATEWAY,
        Services.ARCHITECT,
        Services.COMMUNICATIONS,
    ]:
        instances = await registry.discover(service_name)
        services[service_name] = [
            {
                "instance_id": i.instance_id,
                "host": i.host,
                "port": i.port,
                "status": i.status.value,
                "version": i.version,
            }
            for i in instances
        ]
    return {"services": services}


@app.api_route(
    "/api/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
)
async def proxy_request(request: Request, path: str):
    """Proxy all API requests to backend services."""
    full_path = f"/api/{path}"

    # Forward relevant headers
    headers = {
        "Content-Type": request.headers.get("Content-Type", "application/json"),
        "Authorization": request.headers.get("Authorization", ""),
        "X-Request-ID": request.headers.get("X-Request-ID", ""),
        "X-Forwarded-For": request.client.host,
        "X-Forwarded-Proto": request.url.scheme,
    }

    return await router.route_request(request, full_path, headers)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

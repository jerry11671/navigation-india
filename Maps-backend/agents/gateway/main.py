"""
Gateway Agent - Entry point for all external traffic.

This agent acts as the security gateway, implementing:
- Rate limiting to prevent DDoS
- Request forwarding to internal agents
- JSON payload sanitization
- Service-to-service authentication
"""

import platform

if platform.system() != "Windows":
    try:
        import uvloop  # type: ignore

        uvloop.install()
    except Exception:
        pass

import asyncio
import json
import os
import re
import copy
import sys
from contextlib import asynccontextmanager
from enum import Enum
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import time

import httpx
from fastapi import APIRouter, BackgroundTasks, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, ORJSONResponse
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel, ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from shared.logger import logger
from shared.redis_client import get_redis
from shared.security import generate_psk_token
from shared.blocker_service import BlockerService
from shared.subscription_service import SubscriptionService
from shared.factory import ServiceFactory
from shared.runtime_config import build_internal_services
from shared.boot_state import BootState
from shared.circuit_breaker import (
    CircuitBreakerConfig,
    CircuitBreakerOpenError,
    get_circuit_breaker_with_config,
)
from core.bootstrap.sentinel import AUXILIARY_AGENTS, run_startup_sentinel
from core.network import HttpClientSingleton
from domain.interfaces import IRepository, ILogger
from agents.gateway.unified_command_center import (
    UnifiedCommandCenter,
    ValidationStatus,
    CompressionMiddleware,
    CacheMiddleware
)


# ============================================================================
# Configuration
# ============================================================================

# Internal service endpoints (using Docker DNS)
# Now resolved dynamically via ServiceDiscovery
INTERNAL_SERVICES = build_internal_services()


_aux_circuit_breakers: Dict[str, Any] = {}


def _get_aux_breaker(service_name: str):
    if service_name not in _aux_circuit_breakers:
        cfg = CircuitBreakerConfig(
            failure_threshold=5,
            window_seconds=10.0,
            timeout=10.0,
        )
        _aux_circuit_breakers[service_name] = get_circuit_breaker_with_config(
            name=f"aux::{service_name}",
            config=cfg,
            logger=logger,
        )
    return _aux_circuit_breakers[service_name]


class ServiceName(str, Enum):
    matchmaker = "matchmaker"
    archivist = "archivist"
    treasurer = "treasurer"
    supervisor = "supervisor"
    strategist = "strategist"
    registration_passenger = "registration-passenger"
    registration_driver = "registration-driver"
    compliance_audit = "compliance-audit"
    automation_testing = "automation-testing"
    bid_calibration = "bid-calibration"
    cancellation = "cancellation"
    monitoring = "monitoring"
    offer_management = "offer-management"
    outbox_relay = "outbox-relay"
    promotions = "promotions"
    reputation = "reputation"
    safety = "safety"
    subscription = "subscription"


UPSTREAM_OPENAPI_CONFIG = {
    "registration-passenger": {
        "service": ServiceName.registration_passenger,
        "prefix": "/api/v1/passenger",
        "tag": "Passenger Agent",
    },
    "registration-driver": {
        "service": ServiceName.registration_driver,
        "prefix": "/api/v1/driver",
        "tag": "Driver Agent",
    },
    "supervisor": {
        "service": ServiceName.supervisor,
        "prefix": "/api/v1/admin/supervisor",
        "tag": "Supervisor",
    },
    "compliance-audit": {
        "service": ServiceName.compliance_audit,
        "prefix": "/api/v1/admin/compliance",
        "tag": "Compliance Audit",
    },
}


async def load_upstream_openapi_schemas(app: FastAPI) -> None:
    """Fetch and cache upstream OpenAPI schemas for gateway schema merging."""
    schemas: Dict[str, Dict[str, Any]] = {}

    async def _fetch_one(upstream_name: str) -> None:
        base_url = INTERNAL_SERVICES.get(upstream_name)
        if not base_url:
            return
        try:
            async with asyncio.timeout(0.8):
                resp = await HttpClientSingleton.make_request(
                    "GET",
                    f"{base_url}/openapi.json",
                    timeout=0.8,
                )
            if resp.status_code != 200:
                return
            schemas[upstream_name] = HttpClientSingleton.json_loads(resp.content)
        except Exception as e:
            logger.warning(f"Failed to load upstream OpenAPI schema for {upstream_name}: {e}")
            return

    async with asyncio.TaskGroup() as tg:
        for upstream_name in UPSTREAM_OPENAPI_CONFIG.keys():
            tg.create_task(_fetch_one(upstream_name))

    app.state.upstream_openapi = schemas


def _rewrite_openapi_refs(obj: Any, prefix: str) -> Any:
    if isinstance(obj, dict):
        new_obj: Dict[str, Any] = {}
        for k, v in obj.items():
            if k == "$ref" and isinstance(v, str) and v.startswith("#/components/"):
                parts = v.split("/")
                if len(parts) >= 4:
                    parts[-1] = f"{prefix}__{parts[-1]}"
                    new_obj[k] = "/".join(parts)
                else:
                    new_obj[k] = v
            else:
                new_obj[k] = _rewrite_openapi_refs(v, prefix)
        return new_obj
    if isinstance(obj, list):
        return [_rewrite_openapi_refs(i, prefix) for i in obj]
    return obj


def _merge_components(dst: Dict[str, Any], src: Dict[str, Any], prefix: str) -> None:
    src_components = src.get("components") or {}
    if "components" not in dst:
        dst["components"] = {}
    dst_components = dst["components"]

    for section_name, section_obj in src_components.items():
        if not isinstance(section_obj, dict):
            continue
        if section_name not in dst_components:
            dst_components[section_name] = {}

        for name, value in section_obj.items():
            dst_components[section_name][f"{prefix}__{name}"] = _rewrite_openapi_refs(value, prefix)


def _merge_paths(dst: Dict[str, Any], src: Dict[str, Any], path_prefix: str, forced_tag: str, prefix_key: str) -> None:
    src_paths = src.get("paths") or {}
    if "paths" not in dst:
        dst["paths"] = {}
    dst_paths = dst["paths"]

    for path, path_item in src_paths.items():
        new_path = f"{path_prefix}{path}" if path.startswith("/") else f"{path_prefix}/{path}"
        new_item = _rewrite_openapi_refs(path_item, prefix_key)

        if isinstance(new_item, dict):
            for method, op in new_item.items():
                if not isinstance(op, dict):
                    continue
                op["tags"] = [forced_tag]
                if "operationId" in op and isinstance(op["operationId"], str):
                    op["operationId"] = f"{prefix_key}__{op['operationId']}"
        dst_paths[new_path] = new_item


def build_gateway_openapi(app: FastAPI) -> Dict[str, Any]:
    base_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    upstream_schemas: Dict[str, Dict[str, Any]] = getattr(app.state, "upstream_openapi", {}) or {}
    for upstream_name, cfg in UPSTREAM_OPENAPI_CONFIG.items():
        upstream_schema = upstream_schemas.get(upstream_name)
        if not upstream_schema:
            continue

        _merge_components(base_schema, upstream_schema, upstream_name)
        _merge_paths(
            base_schema,
            upstream_schema,
            path_prefix=cfg["prefix"],
            forced_tag=cfg["tag"],
            prefix_key=upstream_name,
        )

    return base_schema

# Unified Command Center instance
command_center: Optional[UnifiedCommandCenter] = None

# Rate limiting configuration
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX_REQUESTS = 100  # per window per IP
RATE_LIMIT_KEY_PREFIX = "rate_limit:"

# Gateway service name for internal auth
GATEWAY_SERVICE_NAME = "gateway"


# ============================================================================
# Rate Limiting
# ============================================================================

class RateLimiter:
    """Rate limiter using Redis sliding window."""
    
    def __init__(self, redis_client, window: int = RATE_LIMIT_WINDOW, max_requests: int = RATE_LIMIT_MAX_REQUESTS):
        self.redis = redis_client
        self.window = window
        self.max_requests = max_requests
    
    def get_client_ip(self, request: Request) -> str:
        """Extract client IP from request."""
        # Check for forwarded headers (from proxy/load balancer)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Take the first IP in the chain
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        if request.client:
            return request.client.host
        
        return "unknown"
    
    async def check_rate_limit(self, request: Request) -> tuple[bool, Optional[int]]:
        """
        Check if request is within rate limit.
        
        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        client_ip = self.get_client_ip(request)
        key = f"{RATE_LIMIT_KEY_PREFIX}{client_ip}"
        
        try:
            # Get current count
            current = self.redis.get(key)
            
            if current is None:
                # First request in window
                self.redis.setex(key, self.window, 1)
                return True, self.max_requests - 1
            
            current_count = int(current)
            
            if current_count >= self.max_requests:
                # Rate limit exceeded
                ttl = self.redis.ttl(key)
                logger.warning(f"Rate limit exceeded for IP: {client_ip} (TTL: {ttl}s)")
                return False, 0
            
            # Increment counter
            new_count = self.redis.incr(key)
            if new_count == 1:
                # Set expiration on first increment after key was created
                self.redis.expire(key, self.window)
            
            remaining = max(0, self.max_requests - new_count)
            return True, remaining
            
        except Exception as e:
            logger.error(f"Rate limiting error: {e}")
            # Fail open - allow request if rate limiting fails
            return True, None


# ============================================================================
# JSON Sanitization
# ============================================================================

class JSONSanitizer:
    """Sanitizes JSON payloads to prevent injection attacks."""
    
    # Dangerous patterns to remove
    DANGEROUS_PATTERNS = [
        (r'<script[^>]*>.*?</script>', ''),  # Script tags
        (r'javascript:', ''),  # JavaScript protocol
        (r'on\w+\s*=', ''),  # Event handlers (onclick, onerror, etc.)
        (r'data:text/html', ''),  # Data URIs with HTML
    ]
    
    # Maximum depth to prevent deeply nested structures
    MAX_DEPTH = 10
    
    # Maximum string length
    MAX_STRING_LENGTH = 10000
    
    @classmethod
    def sanitize_string(cls, value: str, depth: int = 0) -> str:
        """Sanitize a string value."""
        if depth > cls.MAX_DEPTH:
            raise ValueError("Maximum nesting depth exceeded")
        
        if len(value) > cls.MAX_STRING_LENGTH:
            value = value[:cls.MAX_STRING_LENGTH]
        
        # Apply dangerous pattern removal
        for pattern, replacement in cls.DANGEROUS_PATTERNS:
            value = re.sub(pattern, replacement, value, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove null bytes
        value = value.replace('\x00', '')
        
        return value
    
    @classmethod
    def sanitize_value(cls, value: Any, depth: int = 0) -> Any:
        """Recursively sanitize a value."""
        if depth > cls.MAX_DEPTH:
            raise ValueError("Maximum nesting depth exceeded")
        
        if isinstance(value, str):
            return cls.sanitize_string(value, depth)
        elif isinstance(value, dict):
            return {k: cls.sanitize_value(v, depth + 1) for k, v in value.items()}
        elif isinstance(value, list):
            return [cls.sanitize_value(item, depth + 1) for item in value]
        elif isinstance(value, (int, float, bool)) or value is None:
            return value
        else:
            # Convert unknown types to string and sanitize
            return cls.sanitize_string(str(value), depth)
    
    @classmethod
    def sanitize_json(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize a JSON object."""
        try:
            return cls.sanitize_value(data)
        except Exception as e:
            logger.error(f"JSON sanitization error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or potentially dangerous payload"
            )


# ============================================================================
# Request Forwarding
# ============================================================================

class ServiceForwarder:
    """Handles forwarding requests to internal services."""
    
    def __init__(self):
        self._client = None
    
    async def forward_request(
        self,
        service_name: str,
        path: str,
        method: str,
        headers: Dict[str, str],
        body: Optional[Any] = None
    ) -> tuple[int, Dict[str, Any], Dict[str, str]]:
        """
        Forward request to internal service.
        
        Args:
            service_name: Name of the internal service
            path: API path to forward to
            method: HTTP method
            headers: Request headers (will be modified to add auth)
            body: Request body
            
        Returns:
            Tuple of (status_code, response_body, response_headers)
        """
        if service_name not in INTERNAL_SERVICES:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Service '{service_name}' not found"
            )
        
        base_url = INTERNAL_SERVICES[service_name]
        url = f"{base_url}{path}"
        
        # Service-specific timeout (treasurer needs more time for financial ops)
        timeout_s = 15.0 if service_name == "treasurer" else 10.0
        
        # Add internal authentication header
        psk_token = generate_psk_token(GATEWAY_SERVICE_NAME)
        headers["X-Navigate-Identity"] = psk_token
        
        # Remove external headers that shouldn't be forwarded
        headers.pop("host", None)
        headers.pop("x-forwarded-for", None)
        headers.pop("x-real-ip", None)
        headers.pop("content-length", None)
        
        # Retry logic: attempt once, then immediate retry on transient failures
        for attempt in range(2):
            try:
                request_kwargs: Dict[str, Any] = {
                    "method": method,
                    "url": url,
                    "headers": headers,
                    "follow_redirects": False,
                }

                if body is not None:
                    if isinstance(body, (bytes, bytearray)):
                        request_kwargs["content"] = body
                    else:
                        request_kwargs["json"] = body

                # Forward request with service-specific timeout
                response = await HttpClientSingleton.make_request(
                    method=request_kwargs["method"],
                    url=str(request_kwargs["url"]),
                    headers=request_kwargs.get("headers"),
                    json=request_kwargs.get("json"),
                    content=request_kwargs.get("content"),
                    timeout=timeout_s,
                    follow_redirects=bool(request_kwargs.get("follow_redirects", False)),
                )
                
                # Parse response
                try:
                    response_body = HttpClientSingleton.json_loads(response.content)
                except Exception:
                    response_body = {"detail": response.text}
                
                response_headers = dict(response.headers)
                
                logger.info(
                    f"Forwarded {method} {path} to {service_name}: "
                    f"{response.status_code} (attempt {attempt + 1})"
                )
                
                return response.status_code, response_body, response_headers
                
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                if attempt == 0:
                    logger.warning(f"[CRITICAL] Service {service_name} unreachable (attempt 1), retrying immediately...")
                    continue
                else:
                    logger.error(f"[CRITICAL] Service {service_name} unreachable after retry")
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail=f"Agent {service_name} is dormant. Please wake it."
                    )
            except Exception as e:
                logger.error(f"Error forwarding request to {service_name}: {e}")
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Error forwarding to '{service_name}'"
                )
        
        # Should never reach here due to loop logic, but satisfy type checker
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Agent {service_name} is dormant. Please wake it."
        )
    
# ============================================================================
# FastAPI Application
# ============================================================================

rate_limiter: Optional[RateLimiter] = None
service_forwarder: Optional[ServiceForwarder] = None
blocker_service: Optional[BlockerService] = None
subscription_service: Optional[SubscriptionService] = None
command_center: Optional[UnifiedCommandCenter] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for FastAPI application."""
    # ---------------------------------------------------------
    # 1. STARTUP SEQUENCE
    # ---------------------------------------------------------
    service_name = os.getenv("SERVICE_NAME", "gateway")
    app.state.boot = BootState(service=service_name)
    app.state.boot.require_env(["REDIS_HOST", "REDIS_PORT", "REDIS_PASSWORD", "NAVIGATE_PSK"])

    logger.info("GATEWAY INITIATING STARTUP SEQUENCE...")

    # A. Network & Cache
    await HttpClientSingleton.start()
    try:
        get_redis().ping()
        logger.info("Redis Connection: ACTIVE")
    except Exception as e:
        msg = f"FATAL: gateway cannot connect to Redis: {e}"
        logger.error(f"Redis Connection: FAILED ({e})")
        print(msg, file=sys.stderr)
        try:
            app.state.boot.fatal(msg)
        except Exception:
            pass
        raise SystemExit(1)

    # B. Services & Dependencies
    global rate_limiter, service_forwarder, blocker_service, subscription_service, command_center

    # Initialize Core Services
    rate_limiter = RateLimiter(get_redis())
    service_forwarder = ServiceForwarder()

    # Initialize Business Logic
    deps = ServiceFactory.create_all_dependencies(service_name)
    blocker_service = BlockerService(deps["repo"], deps["logger"])
    subscription_service = SubscriptionService(deps["repo"], deps["logger"])

    # Initialize Command Center & Upstreams
    command_center = UnifiedCommandCenter(app)
    await command_center.initialize()

    # 1. Try to check upstreams, but don't die if they fail
    try:
        await run_startup_sentinel(app, INTERNAL_SERVICES)
    except (SystemExit, Exception) as e:
        logger.warning(f"STARTUP CHECK FAILED: {e}")
        logger.warning("GATEWAY STARTING IN DEGRADED MODE (Some upstreams may be unreachable)")
        try:
            app.state.boot.degrade("startup_sentinel_failed")
        except Exception:
            pass

    try:
        await load_upstream_openapi_schemas(app)
    except Exception as e:
        logger.warning(f"Failed to load upstream OpenAPI schemas: {e}")
        try:
            app.state.boot.degrade("openapi_aggregation_failed")
        except Exception:
            pass

    try:
        app.state.boot.mark_ready()
    except Exception:
        pass

    # ---------------------------------------------------------
    # 2. READY STATE (THE "GREEN LIGHT")
    # ---------------------------------------------------------
    # Check environment variable for PORT, default to 8080 for display
    # (Assuming Docker maps 8000->8080)
    display_port = os.getenv("HOST_PORT", "8080")

    print("\n" + "█" * 60)
    print("█" * 60)
    print("█   SYSTEM ONLINE: NAVIGATE GATEWAY (Degraded Mode if errors above)")
    print("█" * 60)
    print(f"█   API Root:    http://localhost:{display_port}")
    print(f"█   Swagger UI:  http://localhost:{display_port}/docs")
    print(f"█   ReDoc:       http://localhost:{display_port}/redoc")
    print(f"█   Health:      http://localhost:{display_port}/health")
    print("█" * 60)
    print("█" * 60 + "\n")

    yield

    # ---------------------------------------------------------
    # 3. SHUTDOWN SEQUENCE
    # ---------------------------------------------------------
    logger.info("GATEWAY SHUTTING DOWN...")
    await HttpClientSingleton.stop()
    logger.info("GATEWAY OFFLINE")
    try:
        app.state.boot.mark_not_ready()
    except Exception:
        pass


app = FastAPI(
    title="Navigate Gateway",
    description="Security gateway and entry point for Navigate ride-sharing system",
    version="1.0.0",
    default_response_class=ORJSONResponse,
    lifespan=lifespan
)


def _flutter_error(*, code: str, message: str) -> Dict[str, str]:
    return {"status": "error", "code": code, "message": message}


@app.exception_handler(StarletteHTTPException)
async def _handle_starlette_http_exception(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return ORJSONResponse(
            status_code=404,
            content=_flutter_error(code="NOT_FOUND", message="Resource not found"),
        )
    if exc.status_code == 405:
        return ORJSONResponse(
            status_code=405,
            content=_flutter_error(code="METHOD_NOT_ALLOWED", message="Method not allowed"),
        )
    if exc.status_code == 429:
        return ORJSONResponse(
            status_code=429,
            content=_flutter_error(code="RATE_LIMITED", message="Too many requests"),
        )
    return ORJSONResponse(
        status_code=int(exc.status_code),
        content=_flutter_error(code="HTTP_ERROR", message="Request failed"),
    )


@app.exception_handler(HTTPException)
async def _handle_fastapi_http_exception(request: Request, exc: HTTPException):
    status_code = int(getattr(exc, "status_code", 500) or 500)
    if status_code == 401:
        code = "UNAUTHORIZED"
        message = "Unauthorized"
    elif status_code == 403:
        code = "FORBIDDEN"
        message = "Forbidden"
    elif status_code == 404:
        code = "NOT_FOUND"
        message = "Resource not found"
    elif status_code == 422:
        code = "VALIDATION_ERROR"
        message = "Invalid request"
    elif status_code == 503:
        code = "SERVICE_UNAVAILABLE"
        message = "Service unavailable"
    elif status_code == 504:
        code = "GATEWAY_TIMEOUT"
        message = "A downstream service did not respond in time"
    else:
        code = "HTTP_ERROR"
        message = "Request failed"

    return ORJSONResponse(
        status_code=status_code,
        content=_flutter_error(code=code, message=message),
    )


@app.exception_handler(RequestValidationError)
async def _handle_request_validation_error(request: Request, exc: RequestValidationError):
    return ORJSONResponse(
        status_code=422,
        content=_flutter_error(code="VALIDATION_ERROR", message="Invalid request"),
    )


@app.exception_handler(asyncio.TimeoutError)
async def _handle_timeout_error(request: Request, exc: asyncio.TimeoutError):
    service = request.path_params.get("service_name")
    if service:
        message = f"Service {service} did not respond in time"
    else:
        message = "A downstream service did not respond in time"
    return ORJSONResponse(
        status_code=504,
        content=_flutter_error(code="GATEWAY_TIMEOUT", message=message),
    )


@app.exception_handler(Exception)
async def _handle_unhandled_error(request: Request, exc: Exception):
    return ORJSONResponse(
        status_code=500,
        content=_flutter_error(code="INTERNAL_ERROR", message="Internal server error"),
    )


def custom_openapi():
    return build_gateway_openapi(app)


app.openapi = custom_openapi

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="gateway")
app.add_middleware(MetricsMiddleware, agent_name="gateway")

# Compression and caching middleware
from fastapi.middleware.gzip import GZipMiddleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CacheMiddleware)


# ============================================================================
# Middleware
# ============================================================================

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware."""
    if rate_limiter:
        is_allowed, remaining = await rate_limiter.check_rate_limit(request)
        
        if not is_allowed:
            return ORJSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content=_flutter_error(code="RATE_LIMITED", message="Too many requests"),
                headers={
                    "X-RateLimit-Limit": str(RATE_LIMIT_MAX_REQUESTS),
                    "X-RateLimit-Remaining": "0",
                    "Retry-After": str(RATE_LIMIT_WINDOW)
                }
            )
        
        # Add rate limit headers
        response = await call_next(request)
        if remaining is not None:
            response.headers["X-RateLimit-Limit"] = str(RATE_LIMIT_MAX_REQUESTS)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
        
        return response
    
    return await call_next(request)

# API Endpoints
# ============================================================================


async def _forward_to_service(service_name: ServiceName, path: str, request: Request) -> JSONResponse:
    if not service_forwarder:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service forwarder not initialized"
        )

    disabled = getattr(request.app.state, "disabled_services", set()) or set()
    if service_name.value in disabled:
        return ORJSONResponse(
            status_code=200,
            content={"data": [], "fallback": True, "service": service_name.value},
        )

    body: Optional[Any] = None
    if request.method in ["POST", "PUT", "PATCH"]:
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                body = await request.json()
                body = JSONSanitizer.sanitize_json(body)
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid JSON payload"
                )
        else:
            body = await request.body()

    status_code, response_body, response_headers = await service_forwarder.forward_request(
        service_name=service_name.value,
        path=path,
        method=request.method,
        headers=dict(request.headers),
        body=body
    )

    return JSONResponse(
        status_code=status_code,
        content=response_body,
        headers=response_headers
    )


@app.api_route(
    "/api/v1/passenger/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False
)
async def passenger_gateway(path: str, request: Request):
    return await _forward_to_service(ServiceName.registration_passenger, f"/{path}", request)


@app.api_route(
    "/api/v1/driver/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False
)
async def driver_gateway(path: str, request: Request):
    return await _forward_to_service(ServiceName.registration_driver, f"/{path}", request)


@app.api_route(
    "/api/v1/admin/supervisor/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False
)
async def supervisor_gateway(path: str, request: Request):
    return await _forward_to_service(ServiceName.supervisor, f"/{path}", request)


@app.api_route(
    "/api/v1/admin/compliance/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False
)
async def compliance_gateway(path: str, request: Request):
    return await _forward_to_service(ServiceName.compliance_audit, f"/{path}", request)


@app.api_route(
    "/api/{service_name}/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False
)
async def proxy_request(
    service_name: ServiceName,
    path: str,
    request: Request,
    background_tasks: BackgroundTasks,
):
    """
    Proxy requests to internal services.
    
    Routes: /api/{service_name}/{path}
    Example: /api/matchmaker/request_ride

    Select an agent from the dropdown and enter the target path (e.g., 'health').
    
    Implements BAU killswitch: Blocks /submit_bid and /accept_bid for suspended drivers.
    """
    if not service_forwarder:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service forwarder not initialized"
        )

    disabled = getattr(request.app.state, "disabled_services", set()) or set()
    if service_name.value in disabled:
        return JSONResponse(
            status_code=200,
            content={"data": [], "fallback": True, "service": service_name.value},
        )
    
    # Subscription Access Control: Check premium subscription for premium features
    premium_endpoints = ["/request_ride"]  # Premium filters require active subscription
    if path in premium_endpoints and subscription_service and request.method == "POST":
        # Extract passenger_id from request body
        try:
            body_bytes = await request.body()
            if body_bytes:
                body = json.loads(body_bytes)
                rider_id = body.get("rider_id") or body.get("passenger_id")
                premium_filters = body.get("premium_filters")
                
                # If premium filters are requested, check subscription
                if rider_id and premium_filters:
                    has_access = subscription_service.has_premium_access(rider_id)
                    if not has_access:
                        logger.warning(
                            f"Passenger {rider_id} attempted to use premium filters without active subscription"
                        )
                        raise HTTPException(
                            status_code=403,
                            detail={
                                "error": "SUBSCRIPTION_REQUIRED",
                                "message": "Premium subscription required for premium filters",
                                "action": "Subscribe to Premium or Elite tier to use premium filters"
                            }
                        )
                    
                    # Check subscription expiry
                    subscription = subscription_service.get_active_subscription(rider_id)
                    if subscription:
                        expiry = datetime.fromisoformat(subscription.expiry_date.replace("Z", "+00:00"))
                        if datetime.utcnow() >= expiry:
                            raise HTTPException(
                                status_code=403,
                                detail={
                                    "error": "SUBSCRIPTION_EXPIRED",
                                    "message": "Your subscription has expired",
                                    "action": "Renew your subscription to continue using premium features",
                                    "expiry_date": subscription.expiry_date
                                }
                            )
            
            # Reset request body for forwarding (create new request with body)
            async def receive():
                return {"type": "http.request", "body": body_bytes}
            request._receive = receive
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error checking subscription access: {e}")
            # Fail open - allow request if subscription check fails
    
    # BAU Killswitch: Check driver compliance for bid endpoints
    blocked_endpoints = ["/submit_bid", "/accept_bid"]
    if path in blocked_endpoints and blocker_service:
        # Extract driver_id from request body
        try:
            if request.method == "POST":
                body_bytes = await request.body()
                if body_bytes:
                    body = json.loads(body_bytes)
                    driver_id = body.get("driver_id") or body.get("bid", {}).get("driver_id")
                    
                    if driver_id:
                        is_blocked, action_message = blocker_service.is_blocked(driver_id, path)
                        if is_blocked:
                            logger.warning(
                                f"Driver {driver_id} blocked from {path}: {action_message}"
                            )
                            raise HTTPException(
                                status_code=status.HTTP_403_FORBIDDEN,
                                detail={
                                    "error": "COMPLIANCE_BLOCK",
                                    "message": action_message,
                                    "blocked_endpoint": path,
                                    "driver_id": driver_id
                                }
                            )
                # Reset request body for forwarding
                request._body = body_bytes
        except json.JSONDecodeError:
            pass  # Continue if body parsing fails
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error checking driver compliance: {e}")
            # Fail open - allow request if compliance check fails
    
    # Get request body
    body: Optional[Any] = None
    if request.method in ["POST", "PUT", "PATCH"]:
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                body = await request.json()
                body = JSONSanitizer.sanitize_json(body)
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid JSON payload"
                )
            except Exception as e:
                logger.error(f"Error processing request body: {e}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Error processing request body"
                )
        else:
            body = await request.body()
    
    target_service = service_name.value

    is_aux = target_service in set(AUXILIARY_AGENTS)
    cb = _get_aux_breaker(target_service) if is_aux else None
    if cb and cb.is_open():
        return ORJSONResponse(
            status_code=200,
            content={"data": [], "fallback": True, "service": target_service},
        )

    try:
        status_code, response_body, response_headers = await service_forwarder.forward_request(
            service_name=target_service,
            path=f"/{path}" if not path.startswith("/") else path,
            method=request.method,
            headers=dict(request.headers),
            body=body
        )
        background_tasks.add_task(
            logger.info,
            f"FORWARDED service={target_service} method={request.method} path=/{path} status={status_code}",
        )
        if cb:
            if status_code >= 500:
                cb.record_failure()
            else:
                cb.record_success()
    except CircuitBreakerOpenError:
        return ORJSONResponse(
            status_code=200,
            content={"data": [], "fallback": True, "service": target_service},
        )
    except HTTPException:
        if cb:
            cb.record_failure()
        raise
    except Exception:
        if cb:
            cb.record_failure()
        raise
    
    # Create response
    return JSONResponse(
        status_code=status_code,
        content=response_body,
        headers=response_headers
    )


@app.get("/health")
async def health_check(response: Response) -> Dict[str, Any]:
    """Health check endpoint."""
    boot: Optional[BootState] = getattr(app.state, "boot", None)
    if boot is None:
        boot = BootState(service="gateway")

    report: Dict[str, Any] = boot.health_payload()
    report["timestamp"] = datetime.utcnow().isoformat() + "Z"
    report["checks"] = {
        "redis": {"status": "unknown"},
        "upstreams": {},
    }

    # Level 0: Gateway dependencies (Redis)
    try:
        redis = get_redis()
        redis.ping()
        report["checks"]["redis"] = {"status": "connected"}
    except Exception as e:
        report["checks"]["redis"] = {"status": "disconnected", "error": str(e)}
        boot.fatal("redis_unavailable")

    # Level 1: Key upstream agents
    upstream_targets = {
        "registration-passenger": INTERNAL_SERVICES.get("registration-passenger"),
        "registration-driver": INTERNAL_SERVICES.get("registration-driver"),
        "subscription": INTERNAL_SERVICES.get("subscription") or "http://subscription:8000",
        "reputation": INTERNAL_SERVICES.get("reputation") or "http://reputation:8000",
        "supervisor": INTERNAL_SERVICES.get("supervisor"),
        "matchmaker": INTERNAL_SERVICES.get("matchmaker"),
        "treasurer": INTERNAL_SERVICES.get("treasurer") or "http://treasurer:8000",
    }

    def _timeout_for(name: str) -> float:
        if name in {"registration-passenger", "registration-driver", "reputation", "subscription", "supervisor"}:
            return 0.3
        if name == "matchmaker":
            return 0.8
        if name == "treasurer":
            return 1.2
        return 0.3

    async def _check_one(name: str, base_url: Optional[str]) -> None:
        if not base_url:
            report["checks"]["upstreams"][name] = {
                "status": "misconfigured",
                "error": "Missing INTERNAL_SERVICES entry",
            }
            report["status"] = "degraded"
            return

        timeout_s = _timeout_for(name)
        start = time.perf_counter()
        try:
            async with asyncio.timeout(timeout_s):
                resp = await HttpClientSingleton.make_request(
                    "GET",
                    f"{base_url}/health",
                    timeout=timeout_s,
                )
            latency_ms = int((time.perf_counter() - start) * 1000)

            entry: Dict[str, Any] = {
                "status": "healthy" if resp.status_code == 200 else "unhealthy",
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
            }

            try:
                entry["body"] = HttpClientSingleton.json_loads(resp.content)
            except Exception:
                entry["body"] = resp.text

            report["checks"]["upstreams"][name] = entry
            if resp.status_code != 200:
                report["status"] = "degraded" if report["status"] == "healthy" else report["status"]

        except Exception as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            if name == "reputation":
                logger.warning(f"Reputation tier1 timeout/failure: {e}")
                report["checks"]["upstreams"][name] = {
                    "status": "fallback",
                    "latency_ms": latency_ms,
                    "body": {"score": 5.0},
                }
            else:
                report["checks"]["upstreams"][name] = {
                    "status": "unreachable",
                    "latency_ms": latency_ms,
                    "error": str(e),
                }
            report["status"] = "degraded" if report["status"] == "healthy" else report["status"]

    async with asyncio.TaskGroup() as tg:
        for name, base_url in upstream_targets.items():
            tg.create_task(_check_one(name, base_url))

    if report["checks"]["redis"].get("status") != "connected" or not boot.is_ready or boot.fatal_error:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    else:
        response.status_code = status.HTTP_200_OK

    report["status"] = boot.health_payload().get("status")
    report["is_ready"] = boot.is_ready
    report["degraded_reasons"] = list(boot.degraded_reasons)
    report["fatal_error"] = boot.fatal_error

    return report


@app.get("/health/ready")
async def health_ready(response: Response) -> Dict[str, Any]:
    """Readiness check endpoint (alias for /health for monitoring compatibility)."""
    return await health_check(response)


@app.get("/")
async def root() -> Dict[str, Any]:
    """Root endpoint."""
    return {
        "service": "Navigate Gateway",
        "status": "online",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "api": "/api/{service_name}/{path}",
            "swagger": "/docs",
            "app_config": "/app/config",
            "validation_queue": "/validation/queue/stream",
            "grafana_proxy": "/grafana/{path:path}"
        }
    }


@app.get(
    "/app/config",
    tags=["📱 Frontend"],
    summary="Get app-load configuration",
    description="""
    ## App-Load Configuration
    
    Returns initial configuration for the frontend app, including feature flags.
    
    ### Feature Flags:
    - `can_request_lady_driver`: Boolean - Whether user can request Lady Driver option
      - Logic: `IF user.gender == 'Female' AND user.is_verified == True THEN True ELSE False`
      - If False: UI should gray out/disable "Lady Driver" option
      - Tooltip: "Safety First: The Lady Driver option is exclusively available to verified female passengers to maintain a secure ecosystem for our partners."
    
    ### Example Response:
    ```json
    {
      "can_request_lady_driver": false,
      "tooltip_message": "Safety First: The Lady Driver option is exclusively available to verified female passengers to maintain a secure ecosystem for our partners.",
      "requires_verification": true
    }
    ```
    """,
    responses={
        200: {
            "description": "App configuration",
            "content": {
                "application/json": {
                    "example": {
                        "can_request_lady_driver": False,
                        "tooltip_message": "Safety First: The Lady Driver option is exclusively available to verified female passengers to maintain a secure ecosystem for our partners.",
                        "requires_verification": True
                    }
                }
            }
        }
    }
)
async def get_app_config(
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get app-load configuration with feature flags.
    
    Returns can_request_lady_driver flag based on user's gender and verification status.
    
    Args:
        user_id: Optional user ID (if authenticated)
        
    Returns:
        App configuration with feature flags
    """
    # Default configuration (for unauthenticated users)
    config = {
        "can_request_lady_driver": False,
        "tooltip_message": "Safety First: The Lady Driver option is exclusively available to verified female passengers to maintain a secure ecosystem for our partners.",
        "requires_verification": True
    }
    
    # If user is authenticated, check entitlements
    if user_id and subscription_service:
        try:
            from domain.entitlement_entities import Capability, SubscriptionTier, UserEntitlements

            subscription_url = INTERNAL_SERVICES.get("subscription") or "http://subscription:8000"

            def _default_entitlements() -> UserEntitlements:
                return UserEntitlements(
                    user_id=user_id,
                    tier=SubscriptionTier.BASIC,
                    capabilities={
                        Capability.CAN_SELECT_LADY_DRIVER.value: False,
                        Capability.EXTRA_CABIN_BAG_ALLOWED.value: False,
                        Capability.MAX_BOOKING_WINDOW_HOURS.value: 2,
                        Capability.ELITE_MATCH.value: False,
                        Capability.PRIORITY_SUPPORT.value: False,
                    },
                    valid_until=datetime.utcnow().isoformat(),
                    is_active=False,
                )

            try:
                async with asyncio.timeout(0.3):
                    resp = await HttpClientSingleton.make_request(
                        "GET",
                        f"{subscription_url}/entitlements/{user_id}",
                        timeout=0.3,
                    )
                if resp.status_code == 200:
                    entitlements = UserEntitlements.from_dict(
                        HttpClientSingleton.json_loads(resp.content)
                    )
                else:
                    entitlements = _default_entitlements()
            except Exception:
                entitlements = _default_entitlements()
            
            # Check can_request_lady_driver capability
            can_request = entitlements.has_capability(Capability.CAN_SELECT_LADY_DRIVER)
            
            config["can_request_lady_driver"] = can_request
            
            if not can_request:
                # Check why it's disabled
                try:
                    # Get passenger profile to determine reason
                    deps = ServiceFactory.create_all_dependencies("gateway")
                    repo = deps["repo"]
                    passenger = repo.get_passenger(user_id)
                    
                    if passenger:
                        is_female = passenger.gender and passenger.gender.upper() in ["FEMALE", "F"]
                        is_verified = passenger.idv_verified
                        
                        if not is_female:
                            config["tooltip_message"] = "The Lady Driver option is exclusively available to verified female passengers."
                        elif not is_verified:
                            config["tooltip_message"] = "Please verify your Government ID to access the Lady Driver option. This ensures the safety of our female driver-partners."
                        else:
                            config["tooltip_message"] = "Safety First: The Lady Driver option is exclusively available to verified female passengers to maintain a secure ecosystem for our partners."
                except Exception as e:
                    logger.warning(f"Failed to get passenger profile for config: {e}")
            
        except Exception as e:
            logger.warning(f"Failed to get entitlements for app config: {e}")
    
    return config


# ============================================================================
# Unified Command Center Endpoints
# ============================================================================

@app.get("/docs", include_in_schema=False)
async def dynamic_swagger(request: Request):
    """
    Dynamic Swagger UI with RBAC-based navigation.
    
    Generates custom HTML based on authenticated admin's JWT role.
    """
    if not command_center:
        raise HTTPException(status_code=503, detail="Command center not initialized")
    
    return await command_center.get_dynamic_swagger(request)


@app.get("/validation/queue/stream")
async def validation_queue_stream(request: Request):
    """
    Server-Sent Events stream for validation queue updates.
    
    Debounced to 2 seconds to reduce browser CPU usage.
    """
    if not command_center:
        raise HTTPException(status_code=503, detail="Command center not initialized")
    
    return StreamingResponse(
        command_center.stream_validation_queue(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


class ValidationRequest(BaseModel):
    """Validation request model."""
    document_id: str
    status: ValidationStatus
    notes: Optional[str] = None


@app.post("/verify/process")
async def process_validation(
    request: Request,
    validation: ValidationRequest
):
    """
    Process document validation (Approve/Reject/Request-Info).
    
    Single endpoint handling all validation actions via 'status' flag.
    On 'Request-Info', triggers async notification via Notification Agent.
    """
    if not command_center:
        raise HTTPException(status_code=503, detail="Command center not initialized")
    
    return await command_center.process_validation(
        request, validation.document_id, validation.status, validation.notes
    )


@app.get("/documents/{document_id}/url")
async def get_document_url(
    request: Request,
    document_id: str,
    bucket: str = "documents"
):
    """
    Get MinIO pre-signed URL for document access.
    
    URLs expire in 10 minutes (lazy-loading for UI).
    """
    if not command_center:
        raise HTTPException(status_code=503, detail="Command center not initialized")
    
    return await command_center.get_pre_signed_url(document_id, bucket)


@app.api_route(
    "/grafana/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False,
)
async def grafana_proxy(request: Request, path: str):
    """
    SSO Proxy for Grafana with RBAC-based access control.
    
    Admin-3: Editor access
    Admin-2: Viewer access
    Admin-1: No access (403)
    """
    if not command_center:
        raise HTTPException(status_code=503, detail="Command center not initialized")
    
    return await command_center.proxy_grafana(request, f"/{path}" if path else "/")


@app.get("/monitoring/live/traffic")
async def live_traffic_stream(
    request: Request,
    query: str = "rate(maps_ride_requests_total[5m])",
    interval: int = 2
):
    """
    Stream live traffic metrics via Prometheus Live Queries.
    
    Uses Grafana's Live API with debounced updates (default: 2 seconds).
    """
    if not command_center:
        raise HTTPException(status_code=503, detail="Command center not initialized")
    
    return StreamingResponse(
        command_center.stream_live_traffic(query, interval),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.get("/monitoring/system/health")
async def system_health(request: Request, agent_name: Optional[str] = None):
    """
    Get system health metrics via Prometheus.
    
    Lightweight data stream for real-time monitoring.
    """
    if not command_center:
        raise HTTPException(status_code=503, detail="Command center not initialized")
    
    return await command_center.get_system_health(agent_name)


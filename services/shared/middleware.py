"""
Shared Middleware for All Services
Includes: Rate limiting, compression, health checks, monitoring
"""

from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger
import time
import psutil
from datetime import datetime
from typing import Callable

# Metrics
http_requests_total = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
http_request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])
http_requests_in_progress = Counter('http_requests_in_progress', 'HTTP requests in progress')

class MonitoringMiddleware(BaseHTTPMiddleware):
    """Middleware for request monitoring and metrics"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Start timing
        start_time = time.time()
        http_requests_in_progress.inc()
        
        # Process request
        try:
            response = await call_next(request)
            
            # Record metrics
            duration = time.time() - start_time
            http_request_duration.labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(duration)
            
            http_requests_total.labels(
                method=request.method,
                endpoint=request.url.path,
                status=response.status_code
            ).inc()
            
            # Add timing header
            response.headers["X-Process-Time"] = str(duration)
            
            return response
            
        except Exception as e:
            logger.error(f"Request error: {e}")
            http_requests_total.labels(
                method=request.method,
                endpoint=request.url.path,
                status=500
            ).inc()
            raise
        finally:
            http_requests_in_progress.dec()

def setup_middleware(app: FastAPI, service_name: str):
    """
    Setup all middleware for a service
    
    Usage:
        from shared.middleware import setup_middleware
        setup_middleware(app, "identity-service")
    """
    
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure based on environment
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # GZIP Compression
    app.add_middleware(
        GZipMiddleware,
        minimum_size=1000,  # Only compress responses > 1KB
        compresslevel=6     # Balance between speed and compression
    )
    
    # Monitoring
    app.add_middleware(MonitoringMiddleware)
    
    # Rate Limiting
    limiter = Limiter(key_func=get_remote_address)
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    
    logger.info(f"✓ Middleware configured for {service_name}")
    
    return limiter

def add_health_endpoints(app: FastAPI, service_name: str, check_redis: Callable = None, check_db: Callable = None):
    """
    Add standardized health check endpoints
    
    Usage:
        from shared.middleware import add_health_endpoints
        add_health_endpoints(app, "identity-service", check_redis=cache.health_check, check_db=db_pool.health_check)
    """
    
    @app.get("/health")
    async def health():
        """Basic health check"""
        return {
            "status": "healthy",
            "service": service_name,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @app.get("/health/detailed")
    async def health_detailed():
        """Detailed health check with dependencies"""
        checks = {
            "service": service_name,
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {}
        }
        
        # Check Redis
        if check_redis:
            try:
                checks["checks"]["redis"] = "healthy" if await check_redis() else "unhealthy"
            except:
                checks["checks"]["redis"] = "unhealthy"
        
        # Check Database
        if check_db:
            try:
                checks["checks"]["database"] = "healthy" if await check_db() else "unhealthy"
            except:
                checks["checks"]["database"] = "unhealthy"
        
        # Check Memory
        memory = psutil.virtual_memory()
        checks["checks"]["memory"] = {
            "percent": memory.percent,
            "status": "healthy" if memory.percent < 85 else "warning"
        }
        
        # Check Disk
        disk = psutil.disk_usage('/')
        checks["checks"]["disk"] = {
            "percent": disk.percent,
            "status": "healthy" if disk.percent < 85 else "warning"
        }
        
        # Overall status
        unhealthy = [k for k, v in checks["checks"].items() if v == "unhealthy" or (isinstance(v, dict) and v.get("status") == "warning")]
        if unhealthy:
            checks["status"] = "degraded"
            checks["issues"] = unhealthy
        
        return checks
    
    @app.get("/metrics")
    async def metrics():
        """Prometheus metrics endpoint"""
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
    
    @app.get("/ready")
    async def readiness():
        """Kubernetes readiness probe"""
        # Check if service is ready to accept traffic
        ready = True
        
        if check_redis:
            try:
                ready = ready and await check_redis()
            except:
                ready = False
        
        if check_db:
            try:
                ready = ready and await check_db()
            except:
                ready = False
        
        if ready:
            return {"status": "ready"}
        else:
            raise HTTPException(status_code=503, detail="Service not ready")
    
    @app.get("/live")
    async def liveness():
        """Kubernetes liveness probe"""
        # Simple check that service is alive
        return {"status": "alive"}
    
    logger.info(f"✓ Health endpoints added for {service_name}")

def get_rate_limiter(app: FastAPI):
    """Get rate limiter instance"""
    return app.state.limiter

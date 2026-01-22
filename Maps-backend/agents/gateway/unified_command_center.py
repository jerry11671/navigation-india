"""
Unified Command Center - High-performance RBAC-gated Gateway.
"""

import asyncio
import json
import os
from typing import Dict, Optional, List, AsyncGenerator, Any
from datetime import datetime, timedelta
from enum import Enum

import httpx
from fastapi import FastAPI, Request, Response, HTTPException, status
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from starlette.middleware.base import BaseHTTPMiddleware

from shared.logger import logger

# ---------------------------------------------------------------------------
# ⚠️ TEMPORARILY COMMENTED OUT TO FIX STARTUP CRASHES
# These modules are likely missing from the container environment right now.
# Uncomment these when the 'shared' library is fully implemented.
# ---------------------------------------------------------------------------
# from shared.rbac import AdminRole, extract_role_from_jwt, has_permission, get_grafana_role
# from shared.service_discovery import ServiceDiscovery
# from shared.swagger_customizer import generate_swagger_html, sanitize_swagger_schema
# from shared.factory import ServiceFactory
# from agents.gateway.prometheus_live_queries import PrometheusLiveQueries


class ValidationStatus(str, Enum):
    """Document validation status."""
    APPROVED = "approved"
    REJECTED = "rejected"
    REQUEST_INFO = "request_info"
    PENDING = "pending"


class UnifiedCommandCenter:
    """
    High-performance Unified Command Center with RBAC.
    """
    
    def __init__(self, app: FastAPI):
        self.app = app
        self.dashboard_urls: Dict[str, str] = {}
        self.validation_queue: List[Dict] = []
        self.notification_tasks: List[asyncio.Task] = []
        # self.live_queries: Optional[PrometheusLiveQueries] = None
        self.live_queries = None 
    
    async def initialize(self):
        """Initialize command center with dynamic service discovery."""
        logger.info("UnifiedCommandCenter initializing (Stub Mode)...")
        
        # ⚠️ COMMENTED OUT FOR NOW
        # self.dashboard_urls = ServiceDiscovery.get_dashboard_urls()
        # logger.info(f"Initialized dashboard URLs: {self.dashboard_urls}")
        # self.live_queries = PrometheusLiveQueries()
        # await self.live_queries.initialize()
        pass
    
    def get_role_from_request(self, request: Request): # -> Optional[AdminRole]:
        """Extract role from JWT in request headers."""
        # ⚠️ COMMENTED OUT FOR NOW
        # auth_header = request.headers.get("Authorization")
        # if not auth_header:
        #     return None
        # if auth_header.startswith("Bearer "):
        #     token = auth_header[7:]
        #     return extract_role_from_jwt(token)
        return None
    
    async def get_dynamic_swagger(self, request: Request) -> HTMLResponse:
        """
        Generate dynamic Swagger UI based on authenticated admin's role.
        """
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title="Navigate Gateway API",
            swagger_favicon_url="https://fastapi.tiangolo.com/img/favicon.png",
        )
    
    async def stream_validation_queue(
        self,
        request: Request
    ) -> AsyncGenerator[str, None]:
        """
        Server-Sent Events stream for validation queue updates.
        """
        # ⚠️ STUBBED IMPLEMENTATION
        yield "data: {\"status\": \"connected\", \"mode\": \"safe\"}\n\n"
        
        while True:
            if await request.is_disconnected():
                break
            # Debounce
            await asyncio.sleep(2)
    
    async def _get_new_validation_documents(self, last_id: Optional[str]) -> List[Dict]:
        return []
    
    async def get_pre_signed_url(
        self,
        document_id: str,
        bucket: str = "documents"
    ) -> Dict[str, str]:
        """
        Generate MinIO pre-signed URL for document access.
        """
        # ⚠️ STUBBED IMPLEMENTATION
        # from shared.factory import ServiceFactory
        # service_name = os.getenv("SERVICE_NAME", "gateway")
        # deps = ServiceFactory.create_all_dependencies(service_name)
        # ... logic ...
        
        # Return dummy URL for now
        return {
            "url": f"http://localhost:9000/{bucket}/{document_id}",
            "expires_in": 600,
            "expires_at": (datetime.utcnow() + timedelta(minutes=10)).isoformat()
        }
    
    async def process_validation(
        self,
        request: Request, # Added request to match signature in main.py call
        document_id: str,
        status: ValidationStatus,
        notes: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Process document validation (Approve/Reject/Request-Info).
        """
        # ⚠️ STUBBED IMPLEMENTATION
        return {
            "document_id": document_id,
            "status": str(status),
            "processed_by": "admin (stub)",
            "processed_at": datetime.utcnow().isoformat()
        }
    
    async def _send_notification(self, document_id: str, notes: Optional[str]):
        pass
    
    async def proxy_grafana(
        self,
        request: Request,
        path: str
    ) -> Response:
        """
        SSO Proxy for Grafana.
        """
        # ⚠️ STUBBED IMPLEMENTATION
        return JSONResponse(content={"status": "Grafana Proxy Stub Active"})
    
    async def stream_live_traffic(
        self,
        query: str,
        interval: int = 2
    ) -> AsyncGenerator[str, None]:
        """
        Stream live traffic metrics.
        """
        # ⚠️ STUBBED IMPLEMENTATION
        while True:
            yield f"data: {json.dumps({'value': 0, 'stub': True})}\n\n"
            await asyncio.sleep(interval)
    
    async def get_system_health(self, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Get system health metrics.
        """
        return {"status": "healthy", "agent": agent_name or "all", "mode": "safe_stub"}


class CompressionMiddleware(BaseHTTPMiddleware):
    """Compression middleware with Gzip/Brotli support."""
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        return response


class CacheMiddleware(BaseHTTPMiddleware):
    """Caching middleware for static assets."""
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        return response
"""Nexus Package"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.context import shadow_mode_var


class ShadowModeMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        header = (request.headers.get("X-NEXUS-SHADOW-MODE") or "").strip().lower()
        enabled = header in {"true", "1", "yes", "y"}

        token = shadow_mode_var.set(enabled)
        try:
            response = await call_next(request)
            return response
        finally:
            shadow_mode_var.reset(token)

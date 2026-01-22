"""
PII-Safe Middleware - FastAPI middleware for error handling.

Catches unhandled errors, logs full trace internally, returns sanitized JSON to end-user.
"""

import traceback
from typing import Callable
from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from shared.logger import logger, get_request_id
from shared.exceptions import NavigateException


async def pii_safe_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    PII-safe exception handler middleware.
    
    Logs full trace internally but returns sanitized, action-oriented JSON to end-user.
    
    Args:
        request: FastAPI request
        exc: Exception that was raised
        
    Returns:
        JSONResponse with sanitized error
    """
    request_id = get_request_id() or "unknown"
    
    # Log full trace internally (with PII if needed for debugging)
    logger.error(
        f"Unhandled exception: {type(exc).__name__}: {str(exc)}",
        exc_info=exc,
        extra={
            "request_id": request_id,
            "path": request.url.path,
            "method": request.method,
            "traceback": traceback.format_exc()
        }
    )
    
    # Handle NavigateException (standardized exceptions)
    if isinstance(exc, NavigateException):
        return JSONResponse(
            status_code=exc.http_status,
            content=exc.to_dict()
        )
    
    # Handle FastAPI validation errors
    if isinstance(exc, RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "details": {
                    "errors": exc.errors()
                }
            }
        )
    
    # Handle HTTPException
    if hasattr(exc, "status_code") and hasattr(exc, "detail"):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": "HTTP_ERROR",
                "message": str(exc.detail) if isinstance(exc.detail, str) else exc.detail.get("message", "An error occurred"),
                "details": exc.detail if isinstance(exc.detail, dict) else {}
            }
        )
    
    # Generic error - sanitized response (no PII, no stack traces)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "INTERNAL_ERROR",
            "message": "An unexpected error occurred. Please try again later.",
            "request_id": request_id,
            "action": "If this problem persists, please contact support with the request_id above."
        }
    )


async def request_id_middleware(request: Request, call_next: Callable) -> Response:
    """
    Middleware to extract and set request_id (Correlation ID) from headers.
    
    Looks for 'X-Request-ID' or 'X-Correlation-ID' header.
    If not present, generates a new one.
    
    Args:
        request: FastAPI request
        call_next: Next middleware/endpoint
        
    Returns:
        Response with request_id in headers
    """
    from shared.logger import set_request_id, generate_request_id
    
    # Extract request_id from headers
    request_id = (
        request.headers.get("X-Request-ID") or
        request.headers.get("X-Correlation-ID") or
        generate_request_id()
    )
    
    # Set in context
    set_request_id(request_id)
    
    # Process request
    response = await call_next(request)
    
    # Add request_id to response headers
    response.headers["X-Request-ID"] = request_id
    
    return response

import uuid
from typing import Any, Dict, Optional

import httpx
import jwt
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from shared.exceptions import (
    NavigateException,
    build_error_envelope,
    sanitize_pydantic_validation_errors,
)
from shared.logger import logger


class SafeGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or request.headers.get("X-Correlation-ID")
        if not request_id:
            request_id = uuid.uuid4().hex

        request.state.correlation_id = request_id

        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            return response

        except (ConnectionRefusedError, TimeoutError, httpx.ConnectError, httpx.TimeoutException) as e:
            logger.warning(f"SERVICE_UNREACHABLE request_id={request_id} path={request.url.path} err={e}")
            return JSONResponse(
                status_code=503,
                content=build_error_envelope(
                    request_id=request_id,
                    code="SERVICE_UNREACHABLE",
                    message="A downstream service is unavailable.",
                    details={},
                ),
                headers={"X-Request-ID": request_id},
            )

        except HTTPException as e:
            status_code = int(getattr(e, "status_code", 500) or 500)
            if status_code == 404:
                code = "RESOURCE_NOT_FOUND"
                message = "Resource not found."
            elif status_code == 401:
                code = "UNAUTHORIZED"
                message = "Unauthorized."
            elif status_code == 403:
                code = "FORBIDDEN"
                message = "Not permitted."
            elif status_code == 422:
                code = "VALIDATION_ERROR"
                message = "Malformed input."
            elif status_code == 503:
                code = "SERVICE_UNREACHABLE"
                message = "A downstream service is unavailable."
            else:
                code = "INTERNAL_ERROR"
                message = "Request failed."

            logger.info(
                f"HTTP_EXCEPTION request_id={request_id} path={request.url.path} status={status_code}"
            )
            return JSONResponse(
                status_code=status_code,
                content=build_error_envelope(
                    request_id=request_id,
                    code=code,
                    message=message,
                    details={},
                ),
                headers={"X-Request-ID": request_id},
            )

        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError) as e:
            logger.info(f"AUTH_TOKEN_INVALID request_id={request_id} path={request.url.path} err={e}")
            return JSONResponse(
                status_code=401,
                content=build_error_envelope(
                    request_id=request_id,
                    code="UNAUTHORIZED",
                    message="Invalid or expired token.",
                    details={},
                ),
                headers={"X-Request-ID": request_id},
            )

        except PermissionError as e:
            logger.info(f"FORBIDDEN request_id={request_id} path={request.url.path} err={e}")
            return JSONResponse(
                status_code=403,
                content=build_error_envelope(
                    request_id=request_id,
                    code="FORBIDDEN",
                    message="Not permitted.",
                    details={},
                ),
                headers={"X-Request-ID": request_id},
            )

        except PydanticValidationError as e:
            logger.info(f"VALIDATION_ERROR request_id={request_id} path={request.url.path}")
            details = {"fields": sanitize_pydantic_validation_errors(e.errors())}
            return JSONResponse(
                status_code=422,
                content=build_error_envelope(
                    request_id=request_id,
                    code="VALIDATION_ERROR",
                    message="Malformed input.",
                    details=details,
                ),
                headers={"X-Request-ID": request_id},
            )

        except ValueError as e:
            logger.info(f"VALUE_ERROR request_id={request_id} path={request.url.path} err={e}")
            return JSONResponse(
                status_code=422,
                content=build_error_envelope(
                    request_id=request_id,
                    code="VALIDATION_ERROR",
                    message="Malformed input.",
                    details={},
                ),
                headers={"X-Request-ID": request_id},
            )

        except NavigateException as e:
            logger.info(
                f"NAVIGATE_EXCEPTION request_id={request_id} path={request.url.path} "
                f"code={e.error_code} status={e.http_status}"
            )
            return JSONResponse(
                status_code=e.http_status,
                content=build_error_envelope(
                    request_id=request_id,
                    code=e.error_code,
                    message=e.message,
                    details=e.details,
                ),
                headers={"X-Request-ID": request_id},
            )

        except (MemoryError, RecursionError, SystemError) as e:
            logger.critical(f"SYSTEM_PANIC request_id={request_id} path={request.url.path} err={e}")
            return JSONResponse(
                status_code=500,
                content=build_error_envelope(
                    request_id=request_id,
                    code="SYSTEM_PANIC",
                    message="A critical system error occurred.",
                    details={},
                ),
                headers={"X-Request-ID": request_id},
            )

        except Exception as e:
            logger.error(f"UNHANDLED_ERROR request_id={request_id} path={request.url.path} err={e}")
            return JSONResponse(
                status_code=500,
                content=build_error_envelope(
                    request_id=request_id,
                    code="INTERNAL_ERROR",
                    message="Internal server error.",
                    details={},
                ),
                headers={"X-Request-ID": request_id},
            )

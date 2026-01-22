from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.core.redis import get_redis_client

try:
    from shared.diagnostics import DeepProbe
except Exception:
    DeepProbe = None  # type: ignore

router = APIRouter()


_ORANGE_LATENCY_MS = 500.0


def _color_rank(color: str) -> int:
    if color == "red":
        return 2
    if color == "orange":
        return 1
    return 0


def _worst_color(*colors: str) -> str:
    worst = "green"
    for color in colors:
        if _color_rank(color) > _color_rank(worst):
            worst = color
    return worst


async def _probe_db(*, timeout_s: float) -> tuple[bool, float, str]:
    started = time.perf_counter()

    async def _probe() -> None:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))

    try:
        await asyncio.wait_for(_probe(), timeout=timeout_s)
        return True, (time.perf_counter() - started) * 1000, ""
    except Exception as exc:
        return False, (time.perf_counter() - started) * 1000, str(exc)


async def _probe_redis(*, timeout_s: float) -> tuple[Optional[bool], float, str]:
    if not settings.REDIS_URL or not settings.REDIS_URL.strip():
        return None, 0.0, ""

    started = time.perf_counter()

    async def _probe() -> None:
        client = await get_redis_client()
        if client is None:
            raise RuntimeError("redis_unavailable")

    try:
        await asyncio.wait_for(_probe(), timeout=timeout_s)
        return True, (time.perf_counter() - started) * 1000, ""
    except Exception as exc:
        return False, (time.perf_counter() - started) * 1000, str(exc)


async def _build_health_payload(version: str) -> tuple[int, Dict[str, Any]]:
    db_ok, db_latency_ms, db_error = await _probe_db(timeout_s=2.0)
    db_color = "red" if not db_ok else ("orange" if db_latency_ms > _ORANGE_LATENCY_MS else "green")

    redis_ok, redis_latency_ms, redis_error = await _probe_redis(timeout_s=2.0)
    if redis_ok is None:
        redis_state = "disabled"
        redis_color = "green"
        redis_latency_ms = 0.0
        redis_error = ""
    else:
        redis_state = "up" if redis_ok else "down"
        redis_color = "red" if not redis_ok else ("orange" if redis_latency_ms > _ORANGE_LATENCY_MS else "green")

    overall_color = _worst_color(db_color, redis_color)
    if overall_color == "green":
        status_text = "healthy"
    elif overall_color == "orange":
        status_text = "degraded"
    else:
        status_text = "unhealthy"

    error_code = ""
    if db_color == "red":
        error_code = "db_down"
    elif redis_color == "red":
        error_code = "redis_down"

    payload: Dict[str, Any] = {
        "status": status_text,
        "health_color": overall_color.upper(),
        "db": "up" if db_ok else "down",
        "redis": redis_state,
        "version": version,
        "components": {
            "db": {
                "status": "up" if db_ok else "down",
                "latency_ms": int(db_latency_ms),
                "color": db_color.upper(),
                "error": str(db_error or ""),
            },
            "redis": {
                "status": redis_state,
                "latency_ms": int(redis_latency_ms),
                "color": redis_color.upper(),
                "error": str(redis_error or ""),
            },
        },
        "meta": {
            "env": str(settings.ENV),
            "latency_ms": round(float(db_latency_ms), 2),
            "redis_latency_ms": round(float(redis_latency_ms), 2),
            "thresholds": {
                "orange_latency_ms": int(_ORANGE_LATENCY_MS),
            },
        },
    }

    if error_code:
        payload["error"] = error_code

    try:
        if DeepProbe is not None:
            payload["atlas_tile"] = DeepProbe().generate_atlas_vector(
                tile_id="identity",
                service_name="Identity",
                health_payload=payload,
            )
    except Exception:
        pass

    http_code = status.HTTP_503_SERVICE_UNAVAILABLE if overall_color == "red" else status.HTTP_200_OK
    return http_code, payload


@router.get("/health")
async def health(request: Request, response: Response) -> Dict[str, Any]:
    version = str(getattr(request.app, "version", "") or "")
    status_code, payload = await _build_health_payload(version)
    response.status_code = status_code
    return payload


@router.get("/system/health")
async def system_health(request: Request, response: Response) -> Dict[str, Any]:
    version = str(getattr(request.app, "version", "") or "")
    status_code, payload = await _build_health_payload(version)
    response.status_code = status_code
    return payload


@router.get("/system/status")
async def system_status(request: Request) -> Dict[str, Any]:
    return {
        "service": "identity-service",
        "env": str(settings.ENV),
        "version": str(getattr(request.app, "version", "") or ""),
    }

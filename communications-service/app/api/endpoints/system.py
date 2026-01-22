from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.core.redis import get_redis_client
from app.services.fcm_provider import get_fcm_provider_state

try:
    from shared.diagnostics import DeepProbe
except Exception:
    DeepProbe = None  # type: ignore

router = APIRouter()

_ORANGE_LATENCY_MS = 500.0
_STREAM_KEY = "comms:events:stream"
_GROUP_NAME = "comms:events:group"
_STREAM_LENGTH_ORANGE = 1000
_LAG_ORANGE = 500
_PENDING_ORANGE = 500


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


async def _probe_redis(*, timeout_s: float) -> tuple[bool, float, str, Optional[Any]]:
    started = time.perf_counter()

    async def _probe() -> Any:
        client = await get_redis_client()
        if client is None:
            raise RuntimeError("redis_unavailable")
        return client

    try:
        client = await asyncio.wait_for(_probe(), timeout=timeout_s)
        return True, (time.perf_counter() - started) * 1000, "", client
    except Exception as exc:
        return False, (time.perf_counter() - started) * 1000, str(exc), None


async def _probe_stream(*, client: Any, timeout_s: float) -> Dict[str, Any]:
    started = time.perf_counter()

    async def _probe() -> Dict[str, Any]:
        stream_exists = True
        stream_length: Optional[int] = None

        try:
            info = await client.xinfo_stream(_STREAM_KEY)
            stream_length = int(info.get("length") or 0)
        except Exception as exc:
            msg = str(exc).lower()
            if "no such key" in msg:
                stream_exists = False
                stream_length = 0
            else:
                raise

        try:
            groups = await client.xinfo_groups(_STREAM_KEY)
        except Exception as exc:
            msg = str(exc).lower()
            if "no such key" in msg:
                groups = []
            else:
                raise

        group: Optional[Dict[str, Any]] = None
        for entry in groups or []:
            if str(entry.get("name") or "") == _GROUP_NAME:
                group = entry
                break

        pending: Optional[int] = None
        consumers: Optional[int] = None
        lag: Optional[int] = None
        if group is not None:
            try:
                pending = int(group.get("pending") or 0)
            except Exception:
                pending = None
            try:
                consumers = int(group.get("consumers") or 0)
            except Exception:
                consumers = None
            raw_lag = group.get("lag")
            if raw_lag is not None:
                try:
                    lag = int(raw_lag)
                except Exception:
                    lag = None

        return {
            "stream_key": _STREAM_KEY,
            "group_name": _GROUP_NAME,
            "stream_exists": stream_exists,
            "stream_length": stream_length,
            "group_exists": group is not None,
            "pending": pending,
            "consumers": consumers,
            "lag": lag,
            "error": "",
        }

    try:
        result = await asyncio.wait_for(_probe(), timeout=timeout_s)
        result["latency_ms"] = (time.perf_counter() - started) * 1000
        return result
    except Exception as exc:
        return {
            "stream_key": _STREAM_KEY,
            "group_name": _GROUP_NAME,
            "latency_ms": (time.perf_counter() - started) * 1000,
            "error": str(exc),
        }


async def _build_health_payload(version: str) -> tuple[int, Dict[str, Any]]:
    db_ok, db_latency_ms, db_error = await _probe_db(timeout_s=2.0)
    db_color = "red" if not db_ok else ("orange" if db_latency_ms > _ORANGE_LATENCY_MS else "green")

    redis_ok, redis_latency_ms, redis_error, redis_client = await _probe_redis(timeout_s=2.0)
    redis_color = "red" if not redis_ok else ("orange" if redis_latency_ms > _ORANGE_LATENCY_MS else "green")

    stream_info: Dict[str, Any] = {}
    stream_color = "green"

    if redis_ok and redis_client is not None:
        stream_info = await _probe_stream(client=redis_client, timeout_s=2.0)
        if str(stream_info.get("error") or "").strip():
            stream_color = "orange"
        else:
            try:
                stream_length = int(stream_info.get("stream_length") or 0)
            except Exception:
                stream_length = 0

            if stream_length > _STREAM_LENGTH_ORANGE:
                stream_color = "orange"

            lag = stream_info.get("lag")
            if isinstance(lag, int) and lag > _LAG_ORANGE:
                stream_color = "orange"

            pending = stream_info.get("pending")
            if isinstance(pending, int) and pending > _PENDING_ORANGE:
                stream_color = "orange"

            if stream_info.get("group_exists") is False and stream_length > 0:
                stream_color = "orange"
    else:
        stream_info = {
            "stream_key": _STREAM_KEY,
            "group_name": _GROUP_NAME,
            "error": "redis_unavailable",
        }
        stream_color = "red" if not redis_ok else "green"

    fcm_state = get_fcm_provider_state()
    fcm_mode = str(fcm_state.get("mode") or "").strip().lower()
    if fcm_mode == "firebase":
        fcm_color = "green"
    else:
        fcm_color = "orange" if str(settings.ENV) == "dev" else "red"

    overall_color = _worst_color(db_color, redis_color, stream_color, fcm_color)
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
    elif fcm_color == "red":
        error_code = "fcm_unavailable"

    payload: Dict[str, Any] = {
        "status": status_text,
        "health_color": overall_color.upper(),
        "db": "up" if db_ok else "down",
        "redis": "up" if redis_ok else "down",
        "version": version,
        "components": {
            "db": {
                "status": "up" if db_ok else "down",
                "latency_ms": int(db_latency_ms),
                "color": db_color.upper(),
                "error": str(db_error or ""),
            },
            "redis": {
                "status": "up" if redis_ok else "down",
                "latency_ms": int(redis_latency_ms),
                "color": redis_color.upper(),
                "error": str(redis_error or ""),
            },
            "redis_stream": {
                **stream_info,
                "color": stream_color.upper(),
            },
            "fcm": {
                **fcm_state,
                "color": fcm_color.upper(),
            },
        },
        "meta": {
            "env": str(settings.ENV),
            "db_latency_ms": round(float(db_latency_ms), 2),
            "redis_latency_ms": round(float(redis_latency_ms), 2),
            "fcm_mode": str(fcm_state.get("mode") or ""),
            "fcm_reason": str(fcm_state.get("reason") or ""),
            "thresholds": {
                "orange_latency_ms": int(_ORANGE_LATENCY_MS),
                "stream_length_orange": int(_STREAM_LENGTH_ORANGE),
                "lag_orange": int(_LAG_ORANGE),
                "pending_orange": int(_PENDING_ORANGE),
            },
        },
    }

    if error_code:
        payload["error"] = error_code

    try:
        if DeepProbe is not None:
            payload["atlas_tile"] = DeepProbe().generate_atlas_vector(
                tile_id="communications",
                service_name="Communications",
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
        "service": "communications-service",
        "env": str(settings.ENV),
        "version": str(getattr(request.app, "version", "") or ""),
    }

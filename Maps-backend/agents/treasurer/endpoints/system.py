from __future__ import annotations

import asyncio
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Optional

import redis
from fastapi import APIRouter, Request, Response, status

from shared.boot_state import BootState
from shared.diagnostics import DeepProbe

router = APIRouter()

_REQ_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="treasurer_system_req")

_ORANGE_LATENCY_MS = 500.0
_QUEUE_LENGTH_ORANGE = 1000

_QUEUE_KEYS: Dict[str, str] = {
    "payment_queue": "payment_queue",
    "void_payment_queue": "void_payment_queue",
    "penalty_queue": "penalty_queue",
    "dlq_refunds": "DLQ_Refunds",
    "financial_retry_queue": "Financial_Retry_Queue",
}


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


def _db_probe() -> None:
    from shared.resource_provider import get_resource_provider

    provider = get_resource_provider()
    with provider.get_postgres_connection(os.getenv("SERVICE_NAME", "treasurer")) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()


def _redis_probe() -> None:
    redis_host = os.getenv("REDIS_HOST", "Maps-redis")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))
    redis_username = os.getenv("REDIS_USERNAME") or None
    redis_password = os.getenv("REDIS_PASSWORD") or None

    redis_client = redis.Redis(
        host=redis_host,
        port=redis_port,
        username=redis_username,
        password=redis_password,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    redis_client.ping()


def _redis_probe_with_queues() -> Dict[str, Any]:
    redis_host = os.getenv("REDIS_HOST", "Maps-redis")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))
    redis_username = os.getenv("REDIS_USERNAME") or None
    redis_password = os.getenv("REDIS_PASSWORD") or None

    redis_client = redis.Redis(
        host=redis_host,
        port=redis_port,
        username=redis_username,
        password=redis_password,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )

    ping_started = time.perf_counter()
    redis_client.ping()
    ping_latency_ms = (time.perf_counter() - ping_started) * 1000

    queues: Dict[str, Any] = {}
    for label, key in _QUEUE_KEYS.items():
        try:
            queues[label] = int(redis_client.llen(key) or 0)
        except Exception:
            queues[label] = None

    return {
        "queues": queues,
        "ping_latency_ms": ping_latency_ms,
    }


async def _probe_db(*, timeout_s: float) -> tuple[bool, float, str]:
    loop = asyncio.get_running_loop()

    started = time.perf_counter()
    try:
        db_future = loop.run_in_executor(_REQ_EXECUTOR, _db_probe)
        await asyncio.wait_for(db_future, timeout=timeout_s)
        return True, (time.perf_counter() - started) * 1000, ""
    except Exception as exc:
        return False, (time.perf_counter() - started) * 1000, str(exc)


async def _probe_redis(*, timeout_s: float) -> tuple[bool, float, str, Dict[str, Any]]:
    loop = asyncio.get_running_loop()

    started = time.perf_counter()
    try:
        redis_future = loop.run_in_executor(_REQ_EXECUTOR, _redis_probe_with_queues)
        info = await asyncio.wait_for(redis_future, timeout=timeout_s)
        latency_ms = (time.perf_counter() - started) * 1000
        return True, latency_ms, "", info
    except Exception as exc:
        return False, (time.perf_counter() - started) * 1000, str(exc), {}


async def _build_health_payload(version: str, boot: Optional[BootState]) -> tuple[int, Dict[str, Any]]:
    db_ok, db_latency_ms, db_error = await _probe_db(timeout_s=2.0)
    db_color = "red" if not db_ok else ("orange" if db_latency_ms > _ORANGE_LATENCY_MS else "green")

    redis_ok, redis_latency_ms, redis_error, redis_info = await _probe_redis(timeout_s=2.0)
    redis_color = "red" if not redis_ok else ("orange" if redis_latency_ms > _ORANGE_LATENCY_MS else "green")

    queue_info: Dict[str, Any] = {}
    queue_color = "green"
    if redis_ok:
        queue_info = {
            "queue_keys": dict(_QUEUE_KEYS),
            "queues": dict(redis_info.get("queues") or {}),
        }
        for length in (queue_info.get("queues") or {}).values():
            if length is None:
                queue_color = "orange"
                break
            if isinstance(length, int) and length > _QUEUE_LENGTH_ORANGE:
                queue_color = "orange"
                break
    else:
        queue_info = {
            "queue_keys": dict(_QUEUE_KEYS),
            "error": "redis_unavailable",
        }
        queue_color = "red"

    if boot is None:
        boot = BootState(service=os.getenv("SERVICE_NAME", "treasurer"))

    boot_payload = boot.health_payload()
    boot_status = str(boot_payload.get("status") or "").strip().lower()
    if boot_status == "healthy":
        boot_color = "green"
    elif boot_status in {"starting", "degraded"}:
        boot_color = "orange"
    else:
        boot_color = "red"

    overall_color = _worst_color(db_color, redis_color, queue_color, boot_color)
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
            "redis_queues": {
                **queue_info,
                "color": queue_color.upper(),
            },
            "boot": {
                **boot_payload,
                "color": boot_color.upper(),
            },
        },
        "meta": {
            "env": str(os.getenv("ENV", "dev")),
            "db_latency_ms": round(float(db_latency_ms), 2),
            "redis_latency_ms": round(float(redis_latency_ms), 2),
            "razorpay_mode": str(os.getenv("RAZORPAY_MODE") or "").strip().lower(),
            "org_state": str(os.getenv("ORG_STATE_CODE") or "").strip(),
            "org_state_code": str(os.getenv("ORG_STATE_CODE") or "").strip(),
            "thresholds": {
                "orange_latency_ms": int(_ORANGE_LATENCY_MS),
                "queue_length_orange": int(_QUEUE_LENGTH_ORANGE),
            },
        },
    }

    if error_code:
        payload["error"] = error_code

    try:
        payload["atlas_tile"] = DeepProbe().generate_atlas_vector(
            tile_id="treasurer",
            service_name="Treasurer",
            health_payload=payload,
        )
    except Exception:
        pass

    http_code = status.HTTP_503_SERVICE_UNAVAILABLE if overall_color == "red" else status.HTTP_200_OK
    return http_code, payload


@router.get("/health")
async def health(request: Request, response: Response) -> Dict[str, Any]:
    version = str(getattr(request.app, "version", "") or "")
    boot: Optional[BootState] = getattr(request.app.state, "boot", None)
    status_code, payload = await _build_health_payload(version, boot)
    response.status_code = status_code
    return payload


@router.get("/system/health")
async def system_health(request: Request, response: Response) -> Dict[str, Any]:
    version = str(getattr(request.app, "version", "") or "")
    boot: Optional[BootState] = getattr(request.app.state, "boot", None)
    status_code, payload = await _build_health_payload(version, boot)
    response.status_code = status_code
    return payload


@router.get("/system/status")
async def system_status(request: Request) -> Dict[str, Any]:
    boot: Optional[BootState] = getattr(request.app.state, "boot", None)
    if boot is None:
        boot = BootState(service=os.getenv("SERVICE_NAME", "treasurer"))

    payload = boot.health_payload()
    payload["version"] = str(getattr(request.app, "version", "") or "")
    return payload

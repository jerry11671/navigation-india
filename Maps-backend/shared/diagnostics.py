from __future__ import annotations

import asyncio
import inspect
import time
from enum import Enum
from typing import Any, Callable, Dict, List, TypedDict

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None  # type: ignore


class HealthState(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class AtlasVector(TypedDict, total=False):
    tile_id: str
    service: str
    status_color: str
    pulse: bool
    vitality_score: int
    icon: str
    headline: str
    subtext: str
    issues: List[str]
    updated_at_ms: int


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


def _normalize_color(value: Any) -> str:
    raw = str(value or "").strip().upper()
    if raw in {"GREEN", "ORANGE", "RED"}:
        return raw
    return ""


def _status_to_color(status_value: Any) -> str:
    status_raw = str(status_value or "").strip().lower()
    if status_raw in {"healthy", "ok", "up"}:
        return "GREEN"
    if status_raw in {"degraded", "starting", "partial"}:
        return "ORANGE"
    if status_raw in {"unhealthy", "down", "failed", "error"}:
        return "RED"
    return ""


def _default_icon(tile_id: str) -> str:
    key = str(tile_id or "").strip().lower()
    if key == "treasurer":
        return "💳"
    if key == "identity":
        return "🧬"
    if key == "communications":
        return "📨"
    if key == "dispatcher":
        return "🧠"
    return "🛰️"


def probe_system_vitality() -> Dict[str, Any]:
    if not psutil:
        return {"status": "degraded", "meta": {"error": "psutil_missing"}}

    try:
        cpu_percent = float(psutil.cpu_percent(interval=0.1))
        vm = psutil.virtual_memory()
        mem_percent = float(getattr(vm, "percent", 0.0))

        status_text = "healthy"
        if cpu_percent >= 95.0 or mem_percent >= 95.0:
            status_text = "unhealthy"
        elif cpu_percent >= 85.0 or mem_percent >= 85.0:
            status_text = "degraded"

        return {
            "status": status_text,
            "meta": {
                "cpu_percent": round(cpu_percent, 2),
                "memory_percent": round(mem_percent, 2),
            },
        }
    except Exception as exc:
        return {"status": "degraded", "meta": {"error": str(exc)}}


class DeepProbe:
    def probe_system_vitality(self) -> Dict[str, Any]:
        return probe_system_vitality()

    async def probe_redis_extended(
        self,
        *,
        client: Any,
        timeout_s: float = 1.0,
        orange_latency_ms: float = 500.0,
    ) -> Dict[str, Any]:
        started = time.perf_counter()

        async def _probe() -> Any:
            return await _maybe_await(client.ping())

        try:
            await asyncio.wait_for(_probe(), timeout=max(0.1, float(timeout_s)))
            latency_ms = (time.perf_counter() - started) * 1000

            status_text = "healthy"
            if latency_ms > float(orange_latency_ms):
                status_text = "degraded"

            meta: Dict[str, Any] = {
                "latency_ms": round(float(latency_ms), 2),
            }

            try:
                info = await _maybe_await(client.info())
                if isinstance(info, dict):
                    used_memory = info.get("used_memory")
                    connected_clients = info.get("connected_clients")
                    if used_memory is not None:
                        meta["used_memory"] = used_memory
                    if connected_clients is not None:
                        meta["connected_clients"] = connected_clients
            except Exception:
                pass

            return {"status": status_text, "meta": meta}
        except Exception as exc:
            latency_ms = (time.perf_counter() - started) * 1000
            return {
                "status": "unhealthy",
                "meta": {
                    "latency_ms": round(float(latency_ms), 2),
                    "error": str(exc),
                },
            }

    async def probe_db_extended(
        self,
        *,
        probe: Callable[[], Any],
        timeout_s: float = 2.0,
        orange_latency_ms: float = 500.0,
    ) -> Dict[str, Any]:
        started = time.perf_counter()
        loop = asyncio.get_running_loop()

        async def _run_probe() -> Any:
            if inspect.iscoroutinefunction(probe):
                return await probe()  # type: ignore[misc]

            return await loop.run_in_executor(None, probe)

        try:
            await asyncio.wait_for(_run_probe(), timeout=max(0.1, float(timeout_s)))
            latency_ms = (time.perf_counter() - started) * 1000

            status_text = "healthy"
            if latency_ms > float(orange_latency_ms):
                status_text = "degraded"

            return {
                "status": status_text,
                "meta": {
                    "latency_ms": round(float(latency_ms), 2),
                },
            }
        except Exception as exc:
            latency_ms = (time.perf_counter() - started) * 1000
            return {
                "status": "unhealthy",
                "meta": {
                    "latency_ms": round(float(latency_ms), 2),
                    "error": str(exc),
                },
            }

    def generate_atlas_vector(
        self,
        *,
        tile_id: str,
        service_name: str,
        health_payload: Dict[str, Any],
        icon: str = "",
    ) -> AtlasVector:
        status_color = _normalize_color(health_payload.get("health_color"))
        if not status_color:
            status_color = _status_to_color(health_payload.get("status"))
        if not status_color:
            status_color = "ORANGE"

        status_value = str(health_payload.get("status") or "").strip().lower()
        headline = status_value.upper() if status_value else status_color
        if headline == "OK":
            headline = "HEALTHY"

        score = 100
        if status_color == "RED":
            score -= 40
        elif status_color == "ORANGE":
            score -= 10

        issues: List[str] = []
        error_code = str(health_payload.get("error") or "").strip()
        if error_code:
            issues.append(error_code)

        components = health_payload.get("components")
        if isinstance(components, dict):
            for name, comp in components.items():
                if not isinstance(comp, dict):
                    continue
                comp_color = _normalize_color(comp.get("color"))
                if comp_color not in {"ORANGE", "RED"}:
                    continue

                comp_error = str(comp.get("error") or "").strip()
                comp_status = str(comp.get("status") or "").strip()
                if comp_error:
                    issues.append(f"{name}:{comp_error}")
                elif comp_status:
                    issues.append(f"{name}:{comp_status}")
                else:
                    issues.append(f"{name}:{comp_color}")

        try:
            vitality = self.probe_system_vitality()
            meta = vitality.get("meta") if isinstance(vitality, dict) else None
            if isinstance(meta, dict):
                error = str(meta.get("error") or "").strip().lower()
                if error == "psutil_missing" or not psutil:
                    score -= 10
                    issues.append("psutil_missing")

                cpu = meta.get("cpu_percent")
                if isinstance(cpu, (int, float)) and float(cpu) > 80.0:
                    score -= 20
                    issues.append("high_cpu")

                if psutil:
                    try:
                        rss_bytes = int(psutil.Process().memory_info().rss)
                        rss_mb = rss_bytes / (1024 * 1024)
                        if rss_mb > 500.0:
                            score -= 20
                            issues.append("high_ram")
                    except Exception:
                        pass
        except Exception:
            pass

        pulse = status_color in {"ORANGE", "RED"}
        chosen_icon = str(icon or "").strip() or _default_icon(tile_id)

        subtext = ""
        if issues:
            subtext = "; ".join(issues[:3])
        else:
            subtext = "Signal Locked"

        return {
            "tile_id": str(tile_id),
            "service": str(service_name),
            "status_color": status_color,
            "pulse": pulse,
            "vitality_score": int(max(0, min(100, score))),
            "icon": chosen_icon,
            "headline": headline,
            "subtext": subtext,
            "issues": issues,
            "updated_at_ms": int(time.time() * 1000),
        }

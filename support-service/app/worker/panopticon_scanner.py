from __future__ import annotations

import asyncio
import json
import time
import jwt
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import settings
from app.core.redis import get_redis_client


@dataclass(frozen=True)
class ServiceTarget:
    service_id: str
    base_url: str
    port: int
    category: str  # "core", "agent", "infrastructure", "ui"
    depends_on: Tuple[str, ...] = ()  # service_ids this service depends on
    description: str = ""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_int(value: Any) -> Optional[int]:
    try:
        if value is None:
            return None
        return int(value)
    except Exception:
        return None


class PanopticonScanner:
    def __init__(self) -> None:
        self._stop_event = asyncio.Event()
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.PANOPTICON_HTTP_TIMEOUT_SECONDS),
            headers={"X-Service-ID": "panopticon"},
        )

    async def stop(self) -> None:
        self._stop_event.set()
        try:
            await self._client.aclose()
        except Exception:
            pass

    def _internal_auth_headers(self) -> Dict[str, str]:
        secret = str((settings.NAVIGATE_JWT_SECRET or settings.JWT_SECRET) or "").strip()
        if not secret:
            return {}

        now = int(time.time())
        claims = {
            "sub": "support-service",
            "svc": "panopticon",
            "iat": now,
            "exp": now + 60,
        }
        try:
            token = jwt.encode(claims, secret, algorithm="HS256")
        except Exception:
            return {}

        return {"Authorization": f"Bearer {token}"}

    def _treasurer_auth_headers(self) -> Dict[str, str]:
        secret = str((settings.NAVIGATE_JWT_SECRET or settings.JWT_SECRET) or "").strip()
        if not secret:
            return {}

        now = int(time.time())
        claims = {
            "sub": "panopticon",
            "admin_id": "panopticon",
            "role": "admin-3",
            "iat": now,
            "exp": now + 60,
        }
        try:
            token = jwt.encode(claims, secret, algorithm="HS256")
        except Exception:
            return {}

        return {"Authorization": f"Bearer {token}"}

    async def _probe_treasurer(self, target: ServiceTarget) -> Dict[str, Any]:
        url = f"{target.base_url}/fares/simulate"
        payload = {
            "city_id": "GLOBAL",
            "vehicle_type": "auto",
            "dist_km": 10,
            "time_min": 20,
            "confirmed_time": False,
            "driver_sub_tier": "BASIC",
        }
        headers = {"X-Simulation-Mode": "True"}
        headers.update(self._treasurer_auth_headers())

        start = time.perf_counter()
        try:
            resp = await self._client.post(url, json=payload, headers=headers)
        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return {
                "kind": "treasurer_fares_simulate",
                "ok": False,
                "http_status": None,
                "latency_ms": latency_ms,
                "error": f"{type(exc).__name__}",
            }

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code in {401, 403}:
            return {
                "kind": "treasurer_fares_simulate",
                "ok": False,
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
                "error": "auth_failed",
            }

        data: Any = None
        try:
            data = resp.json()
        except Exception:
            data = None

        if resp.status_code != 200 or not isinstance(data, dict):
            return {
                "kind": "treasurer_fares_simulate",
                "ok": False,
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
                "error": f"http_{resp.status_code}",
            }

        total_amount = data.get("total_amount")
        gst_amount = data.get("gst_amount")
        gst_percent = data.get("gst_percent")
        if not isinstance(total_amount, (int, float)) or float(total_amount) <= 0:
            return {
                "kind": "treasurer_fares_simulate",
                "ok": False,
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
                "error": "invalid_total_amount",
            }

        if not isinstance(gst_amount, (int, float)) or not isinstance(gst_percent, (int, float)):
            return {
                "kind": "treasurer_fares_simulate",
                "ok": False,
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
                "error": "invalid_tax_fields",
            }

        return {
            "kind": "treasurer_fares_simulate",
            "ok": True,
            "http_status": resp.status_code,
            "latency_ms": latency_ms,
        }

    async def _probe_comms_stream_lag(self, target: ServiceTarget) -> Dict[str, Any]:
        url = f"{target.base_url}/internal/stream-lag"
        headers = self._internal_auth_headers()

        start = time.perf_counter()
        try:
            resp = await self._client.get(url, headers=headers)
        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return {
                "kind": "comms_stream_lag",
                "ok": False,
                "http_status": None,
                "latency_ms": latency_ms,
                "error": f"{type(exc).__name__}",
            }

        latency_ms = int((time.perf_counter() - start) * 1000)
        data: Any = None
        try:
            data = resp.json()
        except Exception:
            data = None

        if resp.status_code != 200 or not isinstance(data, dict):
            return {
                "kind": "comms_stream_lag",
                "ok": False,
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
                "error": f"http_{resp.status_code}",
            }

        ok = bool(data.get("ok"))
        lag = _safe_int(data.get("lag"))
        pending = _safe_int(data.get("pending"))
        threshold = max(0, int(settings.PANOPTICON_COMMS_STREAM_LAG_THRESHOLD))

        if not ok:
            return {
                "kind": "comms_stream_lag",
                "ok": False,
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
                "lag": lag,
                "pending": pending,
                "error": str(data.get("error") or "probe_failed"),
            }

        if lag is not None and lag > threshold:
            return {
                "kind": "comms_stream_lag",
                "ok": False,
                "http_status": resp.status_code,
                "latency_ms": latency_ms,
                "lag": lag,
                "pending": pending,
                "threshold": threshold,
                "error": "stream_lag_high",
            }

        return {
            "kind": "comms_stream_lag",
            "ok": True,
            "http_status": resp.status_code,
            "latency_ms": latency_ms,
            "lag": lag,
            "pending": pending,
            "threshold": threshold,
        }

    async def _run_probe(self, *, target: ServiceTarget, health_result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not bool(health_result.get("ok")):
            return None

        if target.service_id == "treasurer":
            return await self._probe_treasurer(target)

        if target.service_id == "communications-service":
            return await self._probe_comms_stream_lag(target)

        return None

    async def _enqueue_alert(self, *, service_state: Dict[str, Any], kind: str) -> bool:
        base = str(settings.PANOPTICON_COMMS_URL or "").strip()
        if not base:
            return False

        user_id = str(settings.PANOPTICON_ALERT_USER_ID or "").strip()
        if not user_id:
            return False

        headers = self._internal_auth_headers()
        if not headers:
            return False

        url = f"{base.rstrip('/')}/internal/alerts"
        service_id = str(service_state.get("service_id") or "").strip()
        state = str(service_state.get("state") or "").strip()
        error = str(service_state.get("last_error") or "")
        checked_at = str(service_state.get("checked_at") or "")

        payload = {
            "user_id": user_id,
            "template_slug": "panopticon_alert",
            "category": "CRITICAL",
            "variables": {
                "service_id": service_id,
                "state": state,
                "error": error,
                "checked_at": checked_at,
                "kind": str(kind or "").strip(),
            },
        }

        try:
            resp = await self._client.post(url, json=payload, headers=headers)
        except Exception:
            return False

        return resp.status_code == 200

    async def _process_alerts(self, *, states: List[Dict[str, Any]]) -> None:
        user_id = str(settings.PANOPTICON_ALERT_USER_ID or "").strip()
        if not user_id:
            return

        client = await get_redis_client()
        if client is None:
            return

        for state in states:
            service_id = str(state.get("service_id") or "").strip()
            if not service_id:
                continue
            if service_id == "communications-service":
                continue

            alert_key = f"panopticon:alerted:{service_id}"

            try:
                alerted = await client.get(alert_key)
            except Exception:
                alerted = None

            level = str(state.get("state") or "")
            if level == "RED" and not alerted:
                ok = await self._enqueue_alert(service_state=state, kind="CRITICAL")
                if ok:
                    try:
                        await client.set(alert_key, "1", ex=86400)
                    except Exception:
                        pass
            elif level == "GREEN" and alerted:
                ok = await self._enqueue_alert(service_state=state, kind="RECOVERY")
                if ok:
                    try:
                        await client.delete(alert_key)
                    except Exception:
                        pass

    def _extract_port(self, url: str) -> int:
        """Extract port from URL, default to 80/443 based on scheme."""
        url = str(url or "").strip()
        if not url:
            return 0
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            if parsed.port:
                return parsed.port
            return 443 if parsed.scheme == "https" else 80
        except Exception:
            return 0

    def _targets(self) -> List[ServiceTarget]:
        # Complete service topology with ports, categories, and dependencies
        service_definitions: List[Dict[str, Any]] = [
            # === CORE SERVICES ===
            {
                "service_id": "identity-service",
                "url_setting": settings.PANOPTICON_IDENTITY_URL,
                "default_port": 8010,
                "category": "core",
                "depends_on": ("postgres", "redis"),
                "description": "Authentication, RBAC, user management",
            },
            {
                "service_id": "treasurer",
                "url_setting": settings.PANOPTICON_TREASURER_URL,
                "default_port": 8030,
                "category": "agent",
                "depends_on": ("postgres", "redis", "identity-service"),
                "description": "Financial engine, payments, wallets, tax calculation",
            },
            {
                "service_id": "negotiator-engine",
                "url_setting": settings.PANOPTICON_NEGOTIATOR_URL,
                "default_port": 8006,
                "category": "agent",
                "depends_on": ("redis", "identity-service"),
                "description": "Ride matching, bidding, auction orchestration",
            },
            {
                "service_id": "communications-service",
                "url_setting": settings.PANOPTICON_COMMS_URL,
                "default_port": 8050,
                "category": "core",
                "depends_on": ("redis",),
                "description": "Notifications, SMS, push, email delivery",
            },
            # === EXTENDED AGENTS ===
            {
                "service_id": "training-service",
                "url_setting": settings.PANOPTICON_TRAINING_URL,
                "default_port": 8040,
                "category": "agent",
                "depends_on": ("postgres", "redis", "identity-service"),
                "description": "Driver training, certification, compliance",
            },
            {
                "service_id": "architect-engine",
                "url_setting": settings.PANOPTICON_ARCHITECT_URL,
                "default_port": 8070,
                "category": "agent",
                "depends_on": ("redis",),
                "description": "God Mode, constitution enforcement, code deployment",
            },
            {
                "service_id": "support-service",
                "url_setting": None,  # Self - always included
                "default_port": 8020,
                "category": "core",
                "depends_on": ("postgres", "redis"),
                "description": "Customer support, HITL chatbot, Panopticon",
            },
            # === INFRASTRUCTURE ===
            {
                "service_id": "api-gateway",
                "url_setting": settings.PANOPTICON_API_GATEWAY_URL,
                "default_port": 8000,
                "category": "infrastructure",
                "depends_on": ("redis", "config-server"),
                "description": "Dynamic routing, rate limiting, circuit breaker",
            },
            {
                "service_id": "config-server",
                "url_setting": settings.PANOPTICON_CONFIG_SERVER_URL,
                "default_port": 8099,
                "category": "infrastructure",
                "depends_on": ("redis",),
                "description": "Runtime configuration for Flutter apps",
            },
            # === DATA STORES (virtual nodes for topology) ===
            {
                "service_id": "postgres",
                "url_setting": None,
                "default_port": 5432,
                "category": "datastore",
                "depends_on": (),
                "description": "Primary PostgreSQL database",
            },
            {
                "service_id": "redis",
                "url_setting": None,
                "default_port": 6379,
                "category": "datastore",
                "depends_on": (),
                "description": "Cache, pub/sub, session store",
            },
            # === UI APPLICATIONS (virtual nodes) ===
            {
                "service_id": "driver-ui",
                "url_setting": None,
                "default_port": 3001,
                "category": "ui",
                "depends_on": ("api-gateway", "negotiator-engine", "identity-service", "training-service"),
                "description": "Driver Flutter application",
            },
            {
                "service_id": "customer-ui",
                "url_setting": None,
                "default_port": 3000,
                "category": "ui",
                "depends_on": ("api-gateway", "negotiator-engine", "identity-service"),
                "description": "Customer Flutter application",
            },
            {
                "service_id": "admin-panel",
                "url_setting": None,
                "default_port": 3002,
                "category": "ui",
                "depends_on": ("api-gateway", "identity-service", "support-service", "treasurer"),
                "description": "Admin React dashboard",
            },
        ]

        targets: List[ServiceTarget] = []
        for svc in service_definitions:
            url_setting = svc.get("url_setting")
            url = str(url_setting or "").strip() if url_setting else ""
            
            # Skip services without URLs (except self and virtual nodes)
            if not url and svc["service_id"] not in ("support-service", "postgres", "redis", "driver-ui", "customer-ui", "admin-panel"):
                continue

            port = self._extract_port(url) if url else svc.get("default_port", 0)
            
            targets.append(ServiceTarget(
                service_id=svc["service_id"],
                base_url=url.rstrip("/") if url else "",
                port=port,
                category=svc.get("category", "core"),
                depends_on=tuple(svc.get("depends_on", ())),
                description=svc.get("description", ""),
            ))
        
        return targets

    async def _fetch_health(self, target: ServiceTarget) -> Dict[str, Any]:
        url = f"{target.base_url}/health"
        start = time.perf_counter()
        try:
            resp = await self._client.get(url)
        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return {
                "ok": False,
                "http_status": None,
                "latency_ms": latency_ms,
                "error": f"{type(exc).__name__}",
                "payload": None,
            }

        latency_ms = int((time.perf_counter() - start) * 1000)
        payload: Any = None
        try:
            payload = resp.json()
        except Exception:
            payload = None

        status_text = str((payload or {}).get("status") or "").lower()
        ok = resp.status_code == 200 and status_text in {"healthy", "ok"}

        error_code: Optional[str] = None
        if not ok:
            error_code = str((payload or {}).get("error") or "")
            if not error_code:
                error_code = f"http_{resp.status_code}"

        return {
            "ok": ok,
            "http_status": resp.status_code,
            "latency_ms": latency_ms,
            "error": error_code,
            "payload": payload if isinstance(payload, dict) else None,
        }

    async def _update_state(self, *, service_id: str, result: Dict[str, Any]) -> Dict[str, Any]:
        client = await get_redis_client()
        if client is None:
            return {
                "service_id": service_id,
                "state": "UNKNOWN",
                "consecutive_failures": None,
                "checked_at": _utc_now_iso(),
            }

        key = f"panopticon:state:{service_id}"
        now = _utc_now_iso()

        previous: Dict[str, Any] = {}
        try:
            raw = await client.get(key)
            if raw:
                loaded = json.loads(raw)
                if isinstance(loaded, dict):
                    previous = loaded
        except Exception:
            previous = {}

        fail_count = _safe_int(previous.get("consecutive_failures")) or 0
        ok = bool(result.get("ok"))
        if ok:
            fail_count = 0
        else:
            fail_count += 1

        threshold = max(1, int(settings.PANOPTICON_FAILURE_THRESHOLD))
        if ok:
            state = "GREEN"
        elif fail_count >= threshold:
            state = "RED"
        else:
            state = "YELLOW"

        payload = {
            "service_id": service_id,
            "state": state,
            "consecutive_failures": fail_count,
            "checked_at": now,
            "last_http_status": result.get("http_status"),
            "last_latency_ms": result.get("latency_ms"),
            "last_error": result.get("error"),
            "last_health": (result.get("payload") or {}).get("status"),
            "last_version": (result.get("payload") or {}).get("version"),
            "last_probe": result.get("probe"),
        }

        try:
            await client.set(key, json.dumps(payload, separators=(",", ":"), sort_keys=True), ex=300)
        except Exception:
            pass

        try:
            await client.set(f"panopticon:fails:{service_id}", str(fail_count), ex=300)
        except Exception:
            pass

        return payload

    async def _write_graph(self, *, states: List[Dict[str, Any]], targets: List[ServiceTarget]) -> None:
        client = await get_redis_client()
        if client is None:
            return

        # Build lookup maps
        state_map: Dict[str, Dict[str, Any]] = {
            str(s.get("service_id") or ""): s for s in states
        }
        target_map: Dict[str, ServiceTarget] = {t.service_id: t for t in targets}

        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []
        connection_health: Dict[str, Dict[str, Any]] = {}  # "source->target" -> health info

        overall = "GREEN"

        # Add all service nodes with full metadata
        for target in targets:
            sid = target.service_id
            state_info = state_map.get(sid, {})
            state = str(state_info.get("state") or "UNKNOWN").strip()
            
            # Update overall status
            if state == "RED":
                overall = "RED"
            elif state == "YELLOW" and overall != "RED":
                overall = "YELLOW"

            # Determine if this is a virtual node (no health endpoint)
            is_virtual = target.category in ("datastore", "ui") or not target.base_url

            nodes.append({
                "id": sid,
                "service_id": sid,
                "label": sid,
                "state": state if not is_virtual else "VIRTUAL",
                "category": target.category,
                "port": target.port,
                "description": target.description,
                "depends_on": list(target.depends_on),
                "base_url": target.base_url or None,
                "is_virtual": is_virtual,
                "checked_at": state_info.get("checked_at"),
                "consecutive_failures": state_info.get("consecutive_failures"),
                "latency_ms": state_info.get("last_latency_ms"),
                "http_status": state_info.get("last_http_status"),
                "error": state_info.get("last_error"),
                "version": state_info.get("last_version"),
                "health": state_info.get("last_health"),
                "probe": state_info.get("last_probe"),
            })

            # Create edges based on dependencies
            for dep_id in target.depends_on:
                edge_id = f"{sid}->{dep_id}"
                
                # Determine connection health based on both endpoints
                source_state = state
                dep_state_info = state_map.get(dep_id, {})
                dep_state = str(dep_state_info.get("state") or "UNKNOWN")
                dep_target = target_map.get(dep_id)
                dep_is_virtual = dep_target and (dep_target.category in ("datastore", "ui") or not dep_target.base_url) if dep_target else True

                # Connection is healthy only if both ends are healthy (or virtual)
                if source_state == "RED" or (dep_state == "RED" and not dep_is_virtual):
                    conn_state = "RED"
                elif source_state == "YELLOW" or dep_state == "YELLOW":
                    conn_state = "YELLOW"
                elif source_state == "GREEN" or is_virtual:
                    conn_state = "GREEN" if (dep_state == "GREEN" or dep_is_virtual) else "YELLOW"
                else:
                    conn_state = "UNKNOWN"

                edges.append({
                    "id": edge_id,
                    "source": sid,
                    "target": dep_id,
                    "connection_state": conn_state,
                    "source_port": target.port,
                    "target_port": dep_target.port if dep_target else 0,
                    "source_state": source_state,
                    "target_state": dep_state,
                })

                connection_health[edge_id] = {
                    "source": sid,
                    "target": dep_id,
                    "state": conn_state,
                    "source_port": target.port,
                    "target_port": dep_target.port if dep_target else 0,
                }

        # Calculate statistics
        total_nodes = len(nodes)
        healthy_nodes = sum(1 for n in nodes if n.get("state") == "GREEN")
        degraded_nodes = sum(1 for n in nodes if n.get("state") == "YELLOW")
        failed_nodes = sum(1 for n in nodes if n.get("state") == "RED")
        virtual_nodes = sum(1 for n in nodes if n.get("is_virtual"))

        total_connections = len(edges)
        healthy_connections = sum(1 for e in edges if e.get("connection_state") == "GREEN")
        degraded_connections = sum(1 for e in edges if e.get("connection_state") == "YELLOW")
        failed_connections = sum(1 for e in edges if e.get("connection_state") == "RED")

        # Group nodes by category for layered visualization
        categories = {
            "ui": [n["id"] for n in nodes if n.get("category") == "ui"],
            "infrastructure": [n["id"] for n in nodes if n.get("category") == "infrastructure"],
            "core": [n["id"] for n in nodes if n.get("category") == "core"],
            "agent": [n["id"] for n in nodes if n.get("category") == "agent"],
            "datastore": [n["id"] for n in nodes if n.get("category") == "datastore"],
        }

        graph = {
            "generated_at": _utc_now_iso(),
            "overall": overall,
            "nodes": nodes,
            "edges": edges,
            "categories": categories,
            "connection_health": connection_health,
            "stats": {
                "total_nodes": total_nodes,
                "healthy_nodes": healthy_nodes,
                "degraded_nodes": degraded_nodes,
                "failed_nodes": failed_nodes,
                "virtual_nodes": virtual_nodes,
                "total_connections": total_connections,
                "healthy_connections": healthy_connections,
                "degraded_connections": degraded_connections,
                "failed_connections": failed_connections,
            },
        }

        ttl = max(1, int(settings.PANOPTICON_GRAPH_TTL_SECONDS))
        try:
            await client.set(
                "system:architecture_graph",
                json.dumps(graph, separators=(",", ":"), sort_keys=True),
                ex=ttl,
            )
        except Exception:
            pass

    async def scan_once(self) -> None:
        targets = self._targets()
        if not targets:
            return

        results: List[Tuple[str, Dict[str, Any]]] = []
        for target in targets:
            # Skip virtual nodes (no health endpoint)
            if target.category in ("datastore", "ui") or not target.base_url:
                continue
            res = await self._fetch_health(target)
            probe = await self._run_probe(target=target, health_result=res)
            if probe is not None:
                res["probe"] = probe
                if not bool(probe.get("skipped")) and not bool(probe.get("ok")):
                    res["ok"] = False
                    res["error"] = str(probe.get("error") or "probe_failed")
            results.append((target.service_id, res))

        states: List[Dict[str, Any]] = []
        for service_id, result in results:
            st = await self._update_state(service_id=service_id, result=result)
            states.append(st)

        await self._process_alerts(states=states)

        # Pass all targets (including virtual) for complete topology graph
        await self._write_graph(states=states, targets=targets)

    async def run(self) -> None:
        while not self._stop_event.is_set():
            started = time.perf_counter()
            try:
                await self.scan_once()
            except Exception:
                pass

            elapsed = time.perf_counter() - started
            sleep_s = max(0.2, float(settings.PANOPTICON_SCAN_INTERVAL_SECONDS) - elapsed)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=sleep_s)
            except asyncio.TimeoutError:
                continue

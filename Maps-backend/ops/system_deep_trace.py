import argparse
import importlib.util
import json
import os
import socket
import sys
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import httpx


TARGET_AGENTS = [
    "archivist",
    "automation-testing",
    "bid-calibration",
    "cancellation",
    "compliance-audit",
    "matchmaker",
    "monitoring",
    "offer-management",
    "outbox-relay",
    "promotions",
    "registration-driver",
    "registration-passenger",
    "reputation",
    "safety",
    "strategist",
    "subscription",
    "supervisor",
    "treasurer",
]


@dataclass
class TraceResult:
    name: str
    load_ok: bool
    load_error: Optional[str] = None
    health_ok: Optional[bool] = None
    health_http_status: Optional[int] = None
    health_latency_ms: Optional[int] = None
    health_body: Optional[Any] = None
    health_error: Optional[str] = None


def trace(msg: str) -> None:
    print(f"[TRACE] {msg}")


def success(msg: str) -> None:
    print(f"[SUCCESS] {msg}")


def warn(msg: str) -> None:
    print(f"[WARN] {msg}")


def fail(msg: str) -> None:
    print(f"[FAIL] {msg}")


def separator() -> None:
    trace("---------------------------------------------------")


def repo_root() -> str:
    here = os.path.abspath(os.path.dirname(__file__))
    return os.path.abspath(os.path.join(here, ".."))


def agents_root() -> str:
    return os.path.join(repo_root(), "agents")


def agent_main_path(agent: str) -> str:
    return os.path.join(agents_root(), agent, "main.py")


def import_agent_main_by_path(agent: str) -> Tuple[bool, Optional[str], Optional[Any]]:
    path = agent_main_path(agent)
    if not os.path.exists(path):
        return False, f"Missing file: {path}", None

    module_name = f"deep_trace__{agent.replace('-', '_')}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if not spec or not spec.loader:
        return False, f"Unable to load module spec for {path}", None

    module = importlib.util.module_from_spec(spec)

    try:
        # Ensure repo root is importable (shared/, domain/, adapters/ etc.)
        rr = repo_root()
        if rr not in sys.path:
            sys.path.insert(0, rr)

        spec.loader.exec_module(module)
        return True, None, module
    except Exception as e:
        return False, f"{type(e).__name__}: {e}", None


def env_url_for_agent(agent: str) -> Optional[str]:
    key = f"{agent.upper().replace('-', '_')}_URL"
    return os.getenv(key)


def default_url_for_agent(agent: str) -> str:
    return f"http://{agent}:8000"


def resolve_agent_url(agent: str, mode: str, gateway_url: str) -> str:
    if mode == "gateway":
        # gateway generic proxy; service name is expected to match agent key
        return f"{gateway_url}/api/{agent}/health"

    # direct
    return (env_url_for_agent(agent) or default_url_for_agent(agent)).rstrip("/") + "/health"


def http_health(url: str, timeout_s: float) -> Tuple[bool, Optional[int], Optional[int], Optional[Any], Optional[str]]:
    start = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout_s) as client:
            r = client.get(url)
        latency_ms = int((time.perf_counter() - start) * 1000)

        body: Any
        try:
            body = r.json()
        except Exception:
            body = r.text

        ok = r.status_code == 200
        return ok, r.status_code, latency_ms, body, None
    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return False, None, latency_ms, None, f"{type(e).__name__}: {e}"


def tcp_check(host: str, port: int, timeout_s: float = 2.0) -> Tuple[bool, str]:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout_s)
    try:
        s.connect((host, port))
        return True, "CONNECTED"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"
    finally:
        try:
            s.close()
        except Exception:
            pass


def resource_audit(timeout_s: float) -> Dict[str, Any]:
    audit: Dict[str, Any] = {}

    # Prometheus/Grafana checks (only meaningful if reachable from where script runs)
    grafana_url = os.getenv("GRAFANA_URL", "http://localhost:3000")
    prometheus_url = os.getenv("PROMETHEUS_URL", "http://localhost:9090")

    audit["monitoring"] = {
        "grafana_url": grafana_url,
        "prometheus_url": prometheus_url,
        "grafana_http": http_health(grafana_url.rstrip("/") + "/api/health", timeout_s),
        "prometheus_http": http_health(prometheus_url.rstrip("/") + "/-/healthy", timeout_s),
    }

    # Outbox relay queue check - best effort: Redis TCP connectivity
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))
    ok, detail = tcp_check(redis_host, redis_port, timeout_s=timeout_s)
    audit["outbox-relay"] = {
        "redis_host": redis_host,
        "redis_port": redis_port,
        "redis_tcp": {"ok": ok, "detail": detail},
    }

    # Reputation persistent store hint: DB_PROVIDER + DATABASE_URL (we do not open DB connections here)
    audit["reputation"] = {
        "db_provider": os.getenv("DB_PROVIDER"),
        "database_url_present": bool(os.getenv("DATABASE_URL")),
    }

    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description="Forensic Deep Trace for Maps-monorepo agents")
    parser.add_argument(
        "--mode",
        choices=["gateway", "direct"],
        default="direct",
        help="Handshake mode. 'direct' calls agent_url/health. 'gateway' calls gateway /api/<agent>/health.",
    )
    parser.add_argument("--gateway", default="http://localhost:8080", help="Gateway base URL for --mode gateway")
    parser.add_argument("--timeout", type=float, default=5.0, help="HTTP timeout seconds")
    parser.add_argument("--no-load", action="store_true", help="Skip python dry-load of agent modules")
    parser.add_argument("--json", action="store_true", help="Print JSON summary at end")

    args = parser.parse_args()

    overall_ok = True
    results: Dict[str, TraceResult] = {}

    for agent in TARGET_AGENTS:
        separator()
        trace(f"Target: '{agent}' Agent")
        trace(f"Gateway -> '{agent}': Initiating Handshake...")

        r = TraceResult(name=agent, load_ok=True)

        if not args.no_load:
            trace(f"'{agent}': Loading configuration...")
            ok, err, module = import_agent_main_by_path(agent)
            if ok:
                trace(f"'{agent}': Loading configuration... OK.")

                # Heuristic: if module has app with title/version
                app = getattr(module, "app", None)
                if app is not None:
                    try:
                        r.health_body = {"app_title": getattr(app, "title", None), "app_version": getattr(app, "version", None)}
                    except Exception:
                        pass
            else:
                r.load_ok = False
                r.load_error = err
                fail(f"'{agent}': Loading configuration... FAILED. ({err})")
                overall_ok = False

        # Live handshake (health)
        url = resolve_agent_url(agent, args.mode, args.gateway)
        trace(f"'{agent}': Checking DB Connection... (via /health) ...")
        ok, status_code, latency_ms, body, error = http_health(url, args.timeout)
        r.health_ok = ok
        r.health_http_status = status_code
        r.health_latency_ms = latency_ms
        r.health_body = body
        r.health_error = error

        if ok:
            trace(f"'{agent}': Response -> Gateway: {json.dumps(body) if isinstance(body, dict) else str(body)[:250]}")
            success(f"Agent '{agent}' is FULLY OPERATIONAL.")
        else:
            fail(
                f"Agent '{agent}' handshake FAILED. url={url} http_status={status_code} latency_ms={latency_ms} error={error}"
            )
            overall_ok = False

        results[agent] = r

    separator()
    trace("Environment & Resource Audit")
    audit = resource_audit(args.timeout)
    if args.json:
        print(json.dumps({"agents": {k: vars(v) for k, v in results.items()}, "audit": audit}, indent=2))
    else:
        # minimal summary
        failing = [a for a, rr in results.items() if (not rr.load_ok) or (rr.health_ok is False)]
        if failing:
            warn("Failing agents:")
            for a in failing:
                rr = results[a]
                warn(f"- {a}: load_ok={rr.load_ok} health_ok={rr.health_ok} error={rr.load_error or rr.health_error}")
        else:
            success("All agents passed load + handshake")

        trace(f"Resource audit: redis_tcp_ok={audit.get('outbox-relay', {}).get('redis_tcp', {}).get('ok')}")

    return 0 if overall_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())

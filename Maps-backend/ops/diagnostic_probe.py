import argparse
import json
import sys
import time
from typing import Any, Dict, Optional

import httpx


def _print_json(obj: Any) -> None:
    print(json.dumps(obj, indent=2, sort_keys=False))


def _status_to_exit_code(status: str) -> int:
    if status == "healthy":
        return 0
    if status == "degraded":
        return 2
    return 3


def _summarize_gateway_health(health: Dict[str, Any]) -> Dict[str, Any]:
    checks = health.get("checks") or {}
    upstreams = (checks.get("upstreams") or {}) if isinstance(checks, dict) else {}

    failing = []
    for name, entry in upstreams.items():
        st = (entry or {}).get("status")
        if st not in ("healthy",):
            failing.append({"service": name, "status": st, "detail": entry})

    return {
        "gateway_status": health.get("status"),
        "redis": checks.get("redis"),
        "upstreams_total": len(upstreams),
        "upstreams_failing": failing,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Navigate/Maps Monorepo Diagnostic Probe")
    parser.add_argument("--gateway", default="http://localhost:8080", help="Gateway base URL")
    parser.add_argument("--timeout", type=float, default=5.0, help="HTTP timeout seconds")
    parser.add_argument("--json", action="store_true", help="Print full JSON output")
    parser.add_argument(
        "--direct",
        action="store_true",
        help="Also attempt direct agent checks (requires internal DNS/ports to be reachable from where you run this)",
    )

    args = parser.parse_args()

    report: Dict[str, Any] = {
        "target": {
            "gateway": args.gateway,
            "timeout_s": args.timeout,
        },
        "checks": {},
        "status": "healthy",
        "timestamp": time.time(),
    }

    # Level 1: Gateway /health
    try:
        with httpx.Client(timeout=args.timeout) as client:
            r = client.get(f"{args.gateway}/health")
            report["checks"]["gateway_health_http"] = {
                "http_status": r.status_code,
                "ok": r.status_code == 200,
            }
            gateway_health = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text}
            report["checks"]["gateway_health"] = gateway_health

            if isinstance(gateway_health, dict) and "status" in gateway_health:
                report["status"] = gateway_health.get("status") or "unhealthy"
            else:
                report["status"] = "unhealthy"

    except Exception as e:
        report["checks"]["gateway_health_http"] = {"ok": False, "error": str(e)}
        report["status"] = "unhealthy"

    # Optional: direct checks (useful in Docker network / CI)
    if args.direct:
        direct_targets = {
            "registration-passenger": "http://registration-passenger:8000/health",
            "registration-driver": "http://registration-driver:8000/health",
            "supervisor": "http://supervisor:8000/health",
            "matchmaker": "http://matchmaker:8000/health",
        }
        direct_results: Dict[str, Any] = {}
        try:
            with httpx.Client(timeout=args.timeout) as client:
                for name, url in direct_targets.items():
                    start = time.perf_counter()
                    try:
                        rr = client.get(url)
                        latency_ms = int((time.perf_counter() - start) * 1000)
                        direct_results[name] = {
                            "url": url,
                            "http_status": rr.status_code,
                            "latency_ms": latency_ms,
                            "ok": rr.status_code == 200,
                        }
                    except Exception as e:
                        latency_ms = int((time.perf_counter() - start) * 1000)
                        direct_results[name] = {
                            "url": url,
                            "ok": False,
                            "latency_ms": latency_ms,
                            "error": str(e),
                        }
        except Exception as e:
            direct_results["error"] = str(e)

        report["checks"]["direct_agents"] = direct_results

    # Output
    if args.json:
        _print_json(report)
    else:
        gh = report.get("checks", {}).get("gateway_health")
        if isinstance(gh, dict):
            summary = _summarize_gateway_health(gh)
            print(f"Gateway status: {summary.get('gateway_status')}")
            print(f"Redis: {summary.get('redis')}")
            failing = summary.get("upstreams_failing") or []
            if failing:
                print("Failing upstreams:")
                for item in failing:
                    print(f"- {item.get('service')}: {item.get('status')}")
            else:
                print("All upstreams healthy")
        else:
            print("Gateway health unavailable or non-JSON response")

    return _status_to_exit_code(str(report.get("status")))


if __name__ == "__main__":
    raise SystemExit(main())

import os
import socket
import sys
import time
from datetime import datetime, timezone
from typing import Iterable, List, Optional

import requests


def parse_targets(raw: str) -> List[str]:
    return [t.strip() for t in raw.split(",") if t.strip()]


def is_gaierror(exc: BaseException) -> bool:
    cur: Optional[BaseException] = exc
    while cur is not None:
        if isinstance(cur, socket.gaierror):
            return True
        cur = getattr(cur, "__cause__", None) or getattr(cur, "__context__", None)
    return False


def iter_targets() -> Iterable[str]:
    raw = os.environ.get("TARGETS", "")
    targets = parse_targets(raw)
    if not targets:
        raise RuntimeError("TARGETS env var is required (comma-separated URLs)")
    return targets


def log_line(status: str, target: str, latency_ms: Optional[float], error: Optional[str] = None) -> None:
    ts = datetime.now(timezone.utc).isoformat()
    payload = {
        "ts": ts,
        "status": status,
        "target": target,
        "latency_ms": latency_ms,
        "error": error,
    }
    sys.stdout.write(str(payload) + "\n")
    sys.stdout.flush()


def main() -> int:
    interval_s = float(os.environ.get("INTERVAL_SECONDS", "10"))
    timeout_s = float(os.environ.get("TIMEOUT_SECONDS", "5"))

    targets = list(iter_targets())

    while True:
        for target in targets:
            start = time.perf_counter()
            try:
                resp = requests.get(target, timeout=timeout_s)
                latency_ms = (time.perf_counter() - start) * 1000.0
                if resp.status_code >= 200 and resp.status_code < 400:
                    log_line("ok", target, latency_ms)
                else:
                    log_line("fail", target, latency_ms, f"HTTP {resp.status_code}")
            except requests.RequestException as e:
                latency_ms = (time.perf_counter() - start) * 1000.0
                if is_gaierror(e):
                    log_line("fail", target, latency_ms, "socket.gaierror")
                else:
                    log_line("fail", target, latency_ms, str(e))

        time.sleep(interval_s)


if __name__ == "__main__":
    raise SystemExit(main())

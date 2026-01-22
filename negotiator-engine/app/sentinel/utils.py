from __future__ import annotations

import json
import math
import time
from typing import Any, Dict, Iterable, Optional, Tuple


def utc_now_ms() -> int:
    return int(time.time() * 1000)


def safe_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(float(value))
    except Exception:
        return None


def safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        value_f = float(value)
    except Exception:
        return None
    if not math.isfinite(value_f):
        return None
    return value_f


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def iter_event_dicts(event: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    yield event
    for key in ("payload", "data", "event", "message"):
        nested = event.get(key)
        if isinstance(nested, dict):
            yield nested


def extract_str(event: Dict[str, Any], *keys: str) -> Optional[str]:
    for d in iter_event_dicts(event):
        for key in keys:
            raw = d.get(key)
            if raw is None:
                continue
            value = str(raw).strip()
            if value:
                return value
    return None


def extract_timestamp_ms(event: Dict[str, Any], *, fallback_ms: Optional[int] = None) -> int:
    for d in iter_event_dicts(event):
        for key in (
            "timestamp_ms",
            "ts_ms",
            "t_ms",
            "event_ts_ms",
            "created_at_ms",
            "timestamp",
            "ts",
        ):
            raw = d.get(key)
            ts = safe_int(raw)
            if ts is None:
                continue
            if ts < 10_000_000_000:
                ts = ts * 1000
            return int(ts)

    if fallback_ms is not None:
        return int(fallback_ms)
    return utc_now_ms()


def try_parse_json(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    raw = value.strip()
    if not raw:
        return value
    if raw[0] not in "[{":
        return value
    try:
        return json.loads(raw)
    except Exception:
        return value

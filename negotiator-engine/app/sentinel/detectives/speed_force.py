from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

from app.sentinel.utils import extract_timestamp_ms, haversine_distance_m, iter_event_dicts, safe_float


_MAX_JUMP_M = 10_000.0
_MAX_DT_MS = 2 * 60 * 1000


def _iter_dicts(event: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for d in iter_event_dicts(event):
        yield d
        loc = d.get("location")
        if isinstance(loc, dict):
            yield loc


def _extract_lat_lon(event: Dict[str, Any]) -> Optional[Tuple[float, float]]:
    key_pairs = [
        ("lat", "lon"),
        ("lat", "lng"),
        ("latitude", "longitude"),
        ("driver_lat", "driver_lon"),
        ("rider_lat", "rider_lon"),
        ("gps_lat", "gps_lon"),
        ("gps_latitude", "gps_longitude"),
    ]

    for d in _iter_dicts(event):
        for lat_key, lon_key in key_pairs:
            lat = safe_float(d.get(lat_key))
            lon = safe_float(d.get(lon_key))
            if lat is None or lon is None:
                continue
            return (lat, lon)

    return None


def detect_speed_force(*, user_id: str, event: Dict[str, Any], history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    current = _extract_lat_lon(event)
    if current is None:
        return []

    current_ts = extract_timestamp_ms(event)

    prev: Optional[Tuple[float, float]] = None
    prev_ts: Optional[int] = None

    for e in history[1:]:
        coords = _extract_lat_lon(e)
        if coords is None:
            continue
        ts = extract_timestamp_ms(e, fallback_ms=0)
        if ts <= 0:
            continue
        prev = coords
        prev_ts = ts
        break

    if prev is None or prev_ts is None:
        return []

    dt_ms = current_ts - prev_ts
    if dt_ms <= 0 or dt_ms > _MAX_DT_MS:
        return []

    dist_m = haversine_distance_m(prev[0], prev[1], current[0], current[1])
    if dist_m <= _MAX_JUMP_M:
        return []

    return [
        {
            "violation_type": "IMPOSSIBLE_SPEED",
            "score": 50,
            "evidence": {
                "user_id": user_id,
                "distance_m": dist_m,
                "dt_ms": dt_ms,
                "from": {"lat": prev[0], "lon": prev[1], "timestamp_ms": prev_ts},
                "to": {"lat": current[0], "lon": current[1], "timestamp_ms": current_ts},
            },
        }
    ]

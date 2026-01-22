from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

from app.sentinel.utils import haversine_distance_m, iter_event_dicts, safe_float, safe_int


_MAX_CIRCLE_M = 500.0
_MIN_DURATION_MIN = 30.0


def _iter_dicts(event: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for d in iter_event_dicts(event):
        yield d


def _extract_start_end(event: Dict[str, Any]) -> Optional[Tuple[float, float, float, float]]:
    pairs = [
        ("origin_lat", "origin_lon", "dest_lat", "dest_lon"),
        ("start_lat", "start_lon", "end_lat", "end_lon"),
        ("pickup_lat", "pickup_lon", "dropoff_lat", "dropoff_lon"),
    ]

    for d in _iter_dicts(event):
        for a_lat_k, a_lon_k, b_lat_k, b_lon_k in pairs:
            a_lat = safe_float(d.get(a_lat_k))
            a_lon = safe_float(d.get(a_lon_k))
            b_lat = safe_float(d.get(b_lat_k))
            b_lon = safe_float(d.get(b_lon_k))
            if a_lat is None or a_lon is None or b_lat is None or b_lon is None:
                continue
            return (a_lat, a_lon, b_lat, b_lon)

    return None


def _extract_duration_min(event: Dict[str, Any]) -> Optional[float]:
    for d in _iter_dicts(event):
        for k in (
            "duration_min",
            "duration_minutes",
            "duration_mins",
            "ride_duration_min",
            "ride_duration_minutes",
            "trip_duration_min",
        ):
            v = safe_float(d.get(k))
            if v is None:
                continue
            return v

        for k in (
            "duration_s",
            "duration_sec",
            "duration_seconds",
            "ride_duration_s",
            "ride_duration_seconds",
        ):
            v = safe_float(d.get(k))
            if v is None:
                continue
            return v / 60.0

        start_ms = safe_int(d.get("start_ts_ms")) or safe_int(d.get("start_timestamp_ms"))
        end_ms = safe_int(d.get("end_ts_ms")) or safe_int(d.get("end_timestamp_ms"))
        if start_ms is not None and end_ms is not None and end_ms > start_ms:
            return (end_ms - start_ms) / 60000.0

    return None


def detect_dividend_farming(*, user_id: str, event: Dict[str, Any], history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    coords = _extract_start_end(event)
    if coords is None:
        return []

    duration_min = _extract_duration_min(event)
    if duration_min is None or duration_min < _MIN_DURATION_MIN:
        return []

    dist_m = haversine_distance_m(coords[0], coords[1], coords[2], coords[3])
    if dist_m > _MAX_CIRCLE_M:
        return []

    return [
        {
            "violation_type": "DIVIDEND_FARMING",
            "score": 45,
            "evidence": {
                "user_id": user_id,
                "duration_min": duration_min,
                "start": {"lat": coords[0], "lon": coords[1]},
                "end": {"lat": coords[2], "lon": coords[3]},
                "circle_distance_m": dist_m,
            },
        }
    ]

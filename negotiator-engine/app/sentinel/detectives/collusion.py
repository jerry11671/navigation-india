from __future__ import annotations

from typing import Any, Dict, List, Set

from app.sentinel.utils import extract_str, extract_timestamp_ms


_WINDOW_MS = 24 * 60 * 60 * 1000


def detect_collusion(*, user_id: str, event: Dict[str, Any], history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rider_id = extract_str(event, "rider_id", "user_id", "customer_id", "passenger_id")
    driver_id = extract_str(event, "driver_id")

    if not rider_id or not driver_id:
        return []

    if user_id == rider_id:
        counterparty_id = driver_id
    elif user_id == driver_id:
        counterparty_id = rider_id
    else:
        return []

    now_ms = extract_timestamp_ms(event)
    cutoff_ms = now_ms - _WINDOW_MS

    distinct_ride_ids: Set[str] = set()
    loose_count = 0

    for e in history:
        ts = extract_timestamp_ms(e, fallback_ms=0)
        if ts < cutoff_ms:
            continue

        e_rider = extract_str(e, "rider_id", "user_id", "customer_id", "passenger_id")
        e_driver = extract_str(e, "driver_id")
        if not e_rider or not e_driver:
            continue

        if user_id == e_rider and counterparty_id != e_driver:
            continue
        if user_id == e_driver and counterparty_id != e_rider:
            continue

        ride_id = extract_str(e, "ride_id", "trip_id", "auction_id", "trace_id", "intent_id")
        if ride_id:
            distinct_ride_ids.add(ride_id)
        else:
            loose_count += 1

    match_count = len(distinct_ride_ids) + loose_count

    if match_count <= 3:
        return []

    return [
        {
            "violation_type": "COLLUSION",
            "score": 45,
            "evidence": {
                "user_id": user_id,
                "counterparty_id": counterparty_id,
                "match_count_24h": match_count,
            },
        }
    ]

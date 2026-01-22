from __future__ import annotations

import json
import os
import random
import sys
import time
from pathlib import Path

import redis


_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from app.core.config import settings
except Exception:
    settings = None


def _build_payload() -> dict:
    ghost_id = random.randint(1, 9999)

    statuses = ["NEGOTIATING", "CLOSED", "FAILED"]
    status = random.choices(statuses, weights=[0.7, 0.2, 0.1], k=1)[0]

    customer_bid = random.choice([100, 250, 400, 500])
    driver_floor = random.choice([420, 450, 500, 650])
    gap = max(driver_floor - customer_bid, 0)

    is_haggling = status == "NEGOTIATING" and gap > 0

    logs = [f"User bid ₹{customer_bid}"]
    if is_haggling:
        logs.append(f"Bot countered ₹{max(customer_bid + 20, driver_floor)}")
    if status == "CLOSED":
        logs.append(f"User accepted ₹{driver_floor if gap > 0 else customer_bid}")
    if status == "FAILED":
        logs.append("Auto-reject")

    return {
        "ride_id": f"GHOST-{ghost_id}",
        "status": status,
        "customer_bid": customer_bid,
        "driver_floor": driver_floor,
        "gap": gap,
        "is_haggling": is_haggling,
        "lat": 16.3067,
        "lon": 80.4365,
        "logs": logs,
    }


def main() -> None:
    default_redis_url = "redis://nexus-redis:6379/0"
    settings_redis_url = None
    try:
        settings_redis_url = getattr(settings, "REDIS_URL", None) if settings is not None else None
    except Exception:
        settings_redis_url = None

    redis_url = os.getenv("REDIS_URL") or settings_redis_url or default_redis_url
    client = redis.Redis.from_url(redis_url, decode_responses=True)

    channel = "live_negotiations"

    print(f"ghost_fleet: publishing to redis channel '{channel}' @ {redis_url}")

    while True:
        payload = _build_payload()
        client.publish(channel, json.dumps(payload))
        time.sleep(3)


if __name__ == "__main__":
    main()

import json
import os
import random
import time
from datetime import datetime, timezone
from typing import List, Set

import docker


AUDIT_PATH = "/var/log/titanium/chaos_audit.jsonl"


def _iso8601_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _audit_kill(*, victim: str) -> None:
    os.makedirs(os.path.dirname(AUDIT_PATH), exist_ok=True)
    event = {
        "event": "CHAOS_KILL",
        "victim": str(victim),
        "timestamp": _iso8601_utc(),
    }
    line = json.dumps(event, sort_keys=True, separators=(",", ":"))
    with open(AUDIT_PATH, "a", encoding="utf-8") as f:
        f.write(line)
        f.write("\n")


def _env_int(name: str, default: int) -> int:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return int(default)
    try:
        return int(raw)
    except ValueError:
        return int(default)


def _prefixes() -> List[str]:
    raw = (os.getenv("CHAOS_PREFIXES") or "titanium-").strip()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        parts = ["titanium-"]

    if "titanium_" not in parts:
        parts.append("titanium_")

    return parts


def _excluded_names() -> Set[str]:
    return {
        "titanium-postgres",
        "titanium-redis",
        "titanium-chaos-monkey",
        "titanium_postgres",
        "titanium_redis",
        "titanium_chaos_monkey",
    }


def _eligible(name: str, prefixes: List[str]) -> bool:
    for p in prefixes:
        if name.startswith(p):
            return True
    return False


def main() -> None:
    interval_s = _env_int("CHAOS_INTERVAL_SECONDS", 300)
    if interval_s < 1:
        interval_s = 1

    seed = _env_int("CHAOS_SEED", 1337)
    rng = random.Random(seed)

    prefixes = _prefixes()
    excluded = _excluded_names()

    client = docker.from_env()

    while True:
        time.sleep(interval_s)

        containers = client.containers.list()
        victims = []

        for c in containers:
            name = getattr(c, "name", "") or ""
            if not name:
                continue
            if not _eligible(name, prefixes):
                continue
            if name in excluded:
                continue
            victims.append(c)

        if not victims:
            continue

        victim = rng.choice(victims)
        victim_name = getattr(victim, "name", "") or "unknown"
        victim.kill()
        _audit_kill(victim=victim_name)


if __name__ == "__main__":
    main()

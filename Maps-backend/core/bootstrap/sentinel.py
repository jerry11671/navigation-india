import json
from typing import Any, Dict, Iterable, Set

import httpx
from fastapi import FastAPI

from shared.logger import logger


MANDATORY_AGENTS = [
    "registration-passenger",
    "registration-driver",
    "matchmaker",
    "treasurer",
    "supervisor",
]

AUXILIARY_AGENTS = [
    "promotions",
    "reputation",
    "bid-calibration",
    "archivist",
    "automation-testing",
]


async def run_startup_sentinel(app: FastAPI, internal_services: Dict[str, str]) -> None:
    disabled: Set[str] = set()

    async with httpx.AsyncClient(timeout=3.0) as client:
        failures = []
        for agent in MANDATORY_AGENTS:
            base_url = internal_services.get(agent)
            if not base_url:
                failures.append({"agent": agent, "reason": "missing_url"})
                continue

            try:
                resp = await client.get(f"{base_url}/health")
                if resp.status_code != 200:
                    failures.append({"agent": agent, "reason": f"http_{resp.status_code}"})
            except Exception as e:
                failures.append({"agent": agent, "reason": f"exception:{type(e).__name__}"})

        for agent in AUXILIARY_AGENTS:
            base_url = internal_services.get(agent)
            if not base_url:
                disabled.add(agent)
                continue
            try:
                resp = await client.get(f"{base_url}/health")
                if resp.status_code != 200:
                    disabled.add(agent)
            except Exception:
                disabled.add(agent)

        if failures:
            fatal = {
                "level": "FATAL",
                "event": "STARTUP_SENTINEL_FAILED",
                "failures": failures,
            }
            print(json.dumps(fatal))
            raise SystemExit(1)

    if disabled:
        for agent in sorted(disabled):
            logger.warning(f"Auxiliary Service Down: {agent}")

    app.state.disabled_services = disabled

from __future__ import annotations

import json
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, status

from app.core.redis import get_redis_client

router = APIRouter()


@router.get("/system/architecture-graph")
async def system_architecture_graph() -> Dict[str, Any]:
    client = await get_redis_client()
    if client is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="redis_unavailable")

    raw = await client.get("system:architecture_graph")
    if not raw:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="graph_unavailable")

    try:
        payload = json.loads(raw)
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="graph_corrupt")

    if not isinstance(payload, dict):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="graph_corrupt")

    return payload

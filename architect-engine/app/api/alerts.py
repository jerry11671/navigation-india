from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.core.config import AppConfig

router = APIRouter(prefix="/v1/alerts", tags=["alerts"])


class DuressAlertRequest(BaseModel):
    message: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


@router.post("/duress")
def duress_alert(
    payload: DuressAlertRequest,
    request: Request,
    x_duress_token: str = Header("", alias="X-Duress-Token"),
    x_architect_admin_id: str = Header("", alias="X-Architect-Admin-Id"),
) -> Dict[str, Any]:
    config = AppConfig.from_env()
    if not config.architect_duress_token:
        raise HTTPException(status_code=503, detail="Duress token not configured")
    if x_duress_token != config.architect_duress_token:
        raise HTTPException(status_code=401, detail="Invalid duress token")

    now = int(time.time() * 1000)
    event = {
        "timestamp_ms": now,
        "admin_id": x_architect_admin_id,
        "client_ip": request.client.host if request.client else None,
        "message": payload.message,
        "metadata": payload.metadata,
    }

    base = Path(__file__).resolve().parents[2]
    out_path = base / "duress_alerts.jsonl"
    with out_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")

    return {"ok": True, "timestamp_ms": now}

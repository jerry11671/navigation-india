from __future__ import annotations

from datetime import datetime, timezone
import json
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.auth import AuthContext, require_authenticated
from app.core.redis import get_redis_client

_STREAM_KEY = "comms:events:stream"
_GROUP_NAME = "comms:events:group"

router = APIRouter(prefix="/internal")


def _require_internal_service(ctx: AuthContext) -> str:
    svc = str(ctx.claims.get("svc") or "").strip()
    if not svc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="service_token_required")
    return svc


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_int(value: Any) -> Optional[int]:
    try:
        if value is None:
            return None
        return int(value)
    except Exception:
        return None


class InternalAlertIn(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=128)
    template_slug: str = Field(default="panopticon_alert", min_length=1, max_length=128)
    category: str = Field(default="CRITICAL", min_length=1, max_length=32)
    variables: Dict[str, Any] = Field(default_factory=dict)
    deep_link: str = ""
    click_action: str = "FLUTTER_NOTIFICATION_CLICK"


class InternalAlertOut(BaseModel):
    ok: bool
    message_id: Optional[str] = None


class InternalStreamLagOut(BaseModel):
    ok: bool
    stream_key: str
    group_name: str
    lag: Optional[int] = None
    pending: Optional[int] = None
    last_delivered_id: Optional[str] = None
    checked_at: str
    error: Optional[str] = None


@router.post("/alerts", response_model=InternalAlertOut)
async def enqueue_internal_alert(
    payload: InternalAlertIn,
    ctx: AuthContext = Depends(require_authenticated),
) -> InternalAlertOut:
    svc = _require_internal_service(ctx)

    client = await get_redis_client()
    if client is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="redis_unavailable")

    event = {
        "user_id": payload.user_id.strip(),
        "category": (payload.category or "CRITICAL").strip(),
        "template_slug": (payload.template_slug or "panopticon_alert").strip(),
        "variables": payload.variables or {},
        "deep_link": payload.deep_link or "",
        "click_action": payload.click_action or "FLUTTER_NOTIFICATION_CLICK",
        "enqueued_at_ms": int(time.time() * 1000),
        "source": "internal_api",
        "svc": svc,
    }

    try:
        message_id = await client.xadd(
            _STREAM_KEY,
            {"payload": json.dumps(event, separators=(",", ":"), ensure_ascii=False)},
        )
    except Exception:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="enqueue_failed")

    return InternalAlertOut(ok=True, message_id=str(message_id))


@router.get("/stream-lag", response_model=InternalStreamLagOut)
async def get_stream_lag(
    ctx: AuthContext = Depends(require_authenticated),
) -> InternalStreamLagOut:
    _ = _require_internal_service(ctx)

    client = await get_redis_client()
    if client is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="redis_unavailable")

    try:
        groups = await client.xinfo_groups(_STREAM_KEY)
    except Exception:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="xinfo_groups_failed")

    group_info: Optional[Dict[str, Any]] = None
    for item in groups or []:
        if str((item or {}).get("name") or "").strip() == _GROUP_NAME:
            group_info = item
            break

    if group_info is None:
        return InternalStreamLagOut(
            ok=False,
            stream_key=_STREAM_KEY,
            group_name=_GROUP_NAME,
            checked_at=_utc_now_iso(),
            error="group_not_found",
        )

    last_delivered_id = str(
        group_info.get("last-delivered-id")
        or group_info.get("last_delivered_id")
        or group_info.get("last-delivered")
        or ""
    ).strip()

    return InternalStreamLagOut(
        ok=True,
        stream_key=_STREAM_KEY,
        group_name=_GROUP_NAME,
        lag=_safe_int(group_info.get("lag")),
        pending=_safe_int(group_info.get("pending")),
        last_delivered_id=last_delivered_id or None,
        checked_at=_utc_now_iso(),
    )

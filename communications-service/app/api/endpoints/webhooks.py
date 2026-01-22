from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Request, Header, HTTPException, status
from pydantic import BaseModel

from app.core.redis import get_redis_client

router = APIRouter(prefix="/webhooks")


class MSG91WebhookResponse(BaseModel):
    ok: bool
    message: str


@router.post("/msg91/otp-status", response_model=MSG91WebhookResponse)
async def msg91_otp_status(
    request: Request,
    x_msg91_signature: Optional[str] = Header(None),
) -> MSG91WebhookResponse:
    """
    Receive OTP delivery status updates from MSG91.
    
    MSG91 sends POST requests with the following data:
    - request_id: The OTP request ID
    - mobile: Phone number
    - status: delivered, failed, etc.
    - delivery_time: Timestamp
    """
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload"
        )

    request_id = body.get("request_id", "")
    mobile = body.get("mobile", "")
    delivery_status = body.get("status", "")
    delivery_time = body.get("delivery_time", "")
    
    event = {
        "event_type": "msg91_otp_status",
        "request_id": request_id,
        "mobile": mobile,
        "status": delivery_status,
        "delivery_time": delivery_time,
        "raw_payload": body,
        "received_at_ms": int(time.time() * 1000),
        "signature": x_msg91_signature or "",
    }

    client = await get_redis_client()
    if client:
        try:
            redis_key = f"msg91:otp_status:{request_id}"
            await client.setex(
                redis_key,
                86400,  # 24 hours TTL
                json.dumps(event, separators=(",", ":"), ensure_ascii=False)
            )
            
            await client.xadd(
                "comms:msg91:otp_events",
                {"payload": json.dumps(event, separators=(",", ":"), ensure_ascii=False)},
            )
        except Exception as e:
            pass

    return MSG91WebhookResponse(
        ok=True,
        message=f"OTP status received: {delivery_status}"
    )


@router.get("/msg91/health")
async def msg91_webhook_health() -> Dict[str, Any]:
    """Health check endpoint for MSG91 webhook."""
    return {
        "status": "healthy",
        "webhook": "msg91_otp_status",
        "service": "communications-service"
    }

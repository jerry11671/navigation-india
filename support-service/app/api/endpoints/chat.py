from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import AuthContext, require_authenticated
from app.core.security import encrypt_text
from app.models.ticket import SupportTicket
from app.schemas.chat import ChatEscalateRequest, ChatEscalateResponse

router = APIRouter()


@router.post("/escalate", response_model=ChatEscalateResponse, status_code=201)
async def escalate_chat(
    payload: ChatEscalateRequest,
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> ChatEscalateResponse:
    severity = payload.severity
    if payload.trigger == "safety":
        severity = "CRITICAL"

    stored_payload = {
        "category": "chat_escalation",
        "app": payload.app,
        "trigger": payload.trigger,
        "severity": severity,
        "status": "OPEN",
        "message": payload.message,
        "chat_history": [m.model_dump(mode="json") for m in payload.chat_history],
        "metadata": payload.metadata or {},
        "reporter_subject": ctx.subject,
        "reported_at": datetime.now(timezone.utc).isoformat(),
    }

    ticket = SupportTicket(
        status="OPEN",
        severity=severity,
        encrypted_description=encrypt_text(json.dumps(stored_payload, separators=(",", ":"))),
    )

    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)

    return ChatEscalateResponse(
        ticket_id=ticket.id,
        status=ticket.status,
        severity=ticket.severity,
        message_to_user="I am connecting you to a Senior Support Agent. Please wait.",
    )

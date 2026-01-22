from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

TicketSeverity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
ChatApp = Literal["customer", "driver"]
ChatTrigger = Literal["sentiment", "safety", "low_confidence", "default"]
ChatRole = Literal["user", "bot"]


class ChatHistoryMessage(BaseModel):
    role: ChatRole
    content: str = Field(min_length=1, max_length=2000)
    ts: datetime | None = None


class ChatEscalateRequest(BaseModel):
    app: ChatApp
    severity: TicketSeverity = "HIGH"
    trigger: ChatTrigger
    message: str = Field(min_length=1, max_length=2000)
    chat_history: list[ChatHistoryMessage] = Field(default_factory=list, max_length=50)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatEscalateResponse(BaseModel):
    ticket_id: UUID
    status: str
    severity: TicketSeverity
    message_to_user: str

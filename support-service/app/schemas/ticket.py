from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

TicketSeverity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class TicketCreateRequest(BaseModel):
    description: str = Field(min_length=1, max_length=10000)
    severity: TicketSeverity = "LOW"


class TicketCreateResponse(BaseModel):
    id: UUID
    status: str
    severity: TicketSeverity
    created_at: datetime

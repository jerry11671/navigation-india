from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import encrypt_text
from app.models.ticket import SupportTicket
from app.schemas.ticket import TicketCreateRequest, TicketCreateResponse

router = APIRouter()


@router.post("/create", response_model=TicketCreateResponse)
async def create_ticket(
    payload: TicketCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> TicketCreateResponse:
    ticket = SupportTicket(
        status="OPEN",
        severity=payload.severity,
        encrypted_description=encrypt_text(payload.description),
    )

    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)

    return TicketCreateResponse(
        id=ticket.id,
        status=ticket.status,
        severity=ticket.severity,
        created_at=ticket.created_at,
    )

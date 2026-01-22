from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.ticket import SupportTicket
from app.schemas.stats import LiveStatsResponse

router = APIRouter()


@router.get("/live", response_model=LiveStatsResponse)
async def live_stats(db: AsyncSession = Depends(get_db)) -> LiveStatsResponse:
    total_result = await db.execute(select(func.count()).select_from(SupportTicket))
    total_tickets = int(total_result.scalar_one())

    status_result = await db.execute(select(SupportTicket.status, func.count()).group_by(SupportTicket.status))
    by_status = {row[0]: int(row[1]) for row in status_result.all()}

    severity_result = await db.execute(select(SupportTicket.severity, func.count()).group_by(SupportTicket.severity))
    by_severity = {row[0]: int(row[1]) for row in severity_result.all()}

    return LiveStatsResponse(
        total_tickets=total_tickets,
        by_status=by_status,
        by_severity=by_severity,
        generated_at=datetime.now(timezone.utc),
    )

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, require_authenticated
from app.core.crypto import decrypt_json
from app.core.database import get_db
from app.models.comms import DeliveryStatus, NotificationLog

router = APIRouter()


class NotificationItem(BaseModel):
    id: UUID
    category: str
    delivery_status: str
    content: Any
    error_code: Optional[str] = None
    created_at: datetime
    read_at: Optional[datetime] = None
    delivery_latency_ms: Optional[int] = None


class NotificationListResponse(BaseModel):
    page: int
    limit: int
    items: list[NotificationItem]


class UnreadCountResponse(BaseModel):
    count: int


class MarkReadResponse(BaseModel):
    ok: bool


@router.get("/notifications", response_model=NotificationListResponse)
async def list_notifications(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> NotificationListResponse:
    offset = (page - 1) * limit

    stmt = (
        select(NotificationLog)
        .where(NotificationLog.user_id == ctx.user_id)
        .order_by(NotificationLog.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    result = await db.execute(stmt)
    rows = result.scalars().all()

    items: list[NotificationItem] = []

    for row in rows:
        try:
            content: Any = decrypt_json(row.content_encrypted)
        except Exception:
            content = None

        items.append(
            NotificationItem(
                id=row.id,
                category=str(row.category.value if hasattr(row.category, "value") else row.category),
                delivery_status=str(
                    row.delivery_status.value if hasattr(row.delivery_status, "value") else row.delivery_status
                ),
                content=content,
                error_code=row.error_code,
                created_at=row.created_at,
                read_at=row.read_at,
                delivery_latency_ms=row.delivery_latency_ms,
            )
        )

    return NotificationListResponse(page=page, limit=limit, items=items)


@router.get("/notifications/unread-count", response_model=UnreadCountResponse)
async def unread_count(
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> UnreadCountResponse:
    stmt = select(func.count(NotificationLog.id)).where(
        NotificationLog.user_id == ctx.user_id,
        NotificationLog.read_at.is_(None),
    )

    result = await db.execute(stmt)
    count = int(result.scalar_one())
    return UnreadCountResponse(count=count)


@router.post("/notifications/{notification_id}/mark-read", response_model=MarkReadResponse)
async def mark_read(
    notification_id: UUID,
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> MarkReadResponse:
    stmt = select(NotificationLog).where(
        NotificationLog.id == notification_id,
        NotificationLog.user_id == ctx.user_id,
    )

    result = await db.execute(stmt)
    row = result.scalar_one_or_none()

    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found")

    row.delivery_status = DeliveryStatus.READ
    row.read_at = datetime.now(timezone.utc)

    await db.commit()

    return MarkReadResponse(ok=True)

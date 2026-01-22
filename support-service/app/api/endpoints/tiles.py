import json
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decrypt_text
from app.models.tile import SupportTileDefinition
from app.models.ticket import SupportTicket

router = APIRouter()


class TileCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    query: str = Field(min_length=1, max_length=2048)
    color: str = Field(min_length=1, max_length=32)


class TileCreateResponse(BaseModel):
    id: UUID
    title: str
    query: str
    color: str
    created_at: datetime


class LiveTileResponse(BaseModel):
    id: UUID
    title: str
    query: str
    color: str
    count: int


def _parse_conditions(query: str) -> list[tuple[str, str, str]]:
    parts = [p.strip() for p in query.split("&") if p.strip()]
    conditions: list[tuple[str, str, str]] = []

    for part in parts:
        op = None
        for candidate in (">=", "<=", ">", "<", "="):
            if candidate in part:
                op = candidate
                break

        if not op:
            continue

        key, value = part.split(op, 1)
        key = key.strip().lower()
        value = value.strip()

        if not key or not value:
            continue

        conditions.append((key, op, value))

    return conditions


def _matches_condition(ticket: SupportTicket, payload: dict[str, Any], key: str, op: str, value: str) -> bool:
    if key == "severity":
        if op != "=":
            return False
        return (ticket.severity or "").upper() == value.strip().upper()

    if key == "status":
        if op != "=":
            return False
        return (ticket.status or "").upper() == value.strip().upper()

    if key == "category":
        if op != "=":
            return False
        actual = str(payload.get("category") or "").strip().lower()
        return actual == value.strip().lower()

    if key == "app":
        if op != "=":
            return False
        actual = str(payload.get("app") or "").strip().lower()
        return actual == value.strip().lower()

    if key == "trigger":
        if op != "=":
            return False
        actual = str(payload.get("trigger") or "").strip().lower()
        return actual == value.strip().lower()

    if key == "latency_ms":
        try:
            actual = float(payload.get("latency_ms"))
            expected = float(value)
        except Exception:
            return False

        if op == ">":
            return actual > expected
        if op == ">=":
            return actual >= expected
        if op == "<":
            return actual < expected
        if op == "<=":
            return actual <= expected
        if op == "=":
            return actual == expected
        return False

    return False


async def _compute_mock_count(db: AsyncSession, query: str) -> int:
    conditions = _parse_conditions(query)
    if not conditions:
        return 0

    severity: str | None = None
    status: str | None = None
    needs_payload = False

    for key, op, value in conditions:
        if key == "severity" and op == "=":
            severity = value
        elif key == "status" and op == "=":
            status = value
        else:
            needs_payload = True

    if not needs_payload:
        stmt = select(func.count()).select_from(SupportTicket)
        if severity:
            stmt = stmt.where(SupportTicket.severity == severity.strip().upper())
        if status:
            stmt = stmt.where(SupportTicket.status == status.strip().upper())
        result = await db.execute(stmt)
        return int(result.scalar_one())

    stmt = select(SupportTicket)
    if severity:
        stmt = stmt.where(SupportTicket.severity == severity.strip().upper())
    if status:
        stmt = stmt.where(SupportTicket.status == status.strip().upper())

    result = await db.execute(stmt)
    tickets = result.scalars().all()

    matches = 0

    for ticket in tickets:
        payload: dict[str, Any] = {}

        try:
            plaintext = decrypt_text(ticket.encrypted_description)
            decoded = json.loads(plaintext)
            if isinstance(decoded, dict):
                payload = decoded
        except Exception:
            payload = {}

        ok = True
        for key, op, value in conditions:
            if not _matches_condition(ticket, payload, key, op, value):
                ok = False
                break

        if ok:
            matches += 1

    return matches


@router.post("/create", response_model=TileCreateResponse)
async def create_tile(payload: TileCreateRequest, db: AsyncSession = Depends(get_db)) -> TileCreateResponse:
    tile = SupportTileDefinition(
        name=payload.title,
        criteria={
            "query": payload.query,
            "color": payload.color.strip().lower(),
        },
    )

    db.add(tile)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Tile title already exists")

    await db.refresh(tile)

    criteria: dict[str, Any] = tile.criteria or {}

    return TileCreateResponse(
        id=tile.id,
        title=tile.name,
        query=str(criteria.get("query") or ""),
        color=str(criteria.get("color") or ""),
        created_at=tile.created_at,
    )


@router.get("/live", response_model=list[LiveTileResponse])
async def live_tiles(db: AsyncSession = Depends(get_db)) -> list[LiveTileResponse]:
    result = await db.execute(select(SupportTileDefinition).order_by(SupportTileDefinition.created_at.desc()))
    tiles = result.scalars().all()

    responses: list[LiveTileResponse] = []

    for tile in tiles:
        criteria: dict[str, Any] = tile.criteria or {}
        query = str(criteria.get("query") or "")
        color = str(criteria.get("color") or "")
        count = await _compute_mock_count(db, query)

        responses.append(
            LiveTileResponse(
                id=tile.id,
                title=tile.name,
                query=query,
                color=color,
                count=count,
            )
        )

    if not responses:
        _ = datetime.now(timezone.utc)

    return responses

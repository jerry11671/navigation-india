from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.tile import SupportTileDefinition
from app.schemas.tile import TileCreateRequest, TileCreateResponse

router = APIRouter()


@router.post("/create", response_model=TileCreateResponse)
async def create_tile(
    payload: TileCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> TileCreateResponse:
    tile = SupportTileDefinition(name=payload.name, criteria=payload.criteria)

    db.add(tile)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Tile name already exists")

    await db.refresh(tile)

    return TileCreateResponse(
        id=tile.id,
        name=tile.name,
        criteria=tile.criteria,
        created_at=tile.created_at,
    )

from datetime import datetime
from typing import Any, Dict
from uuid import UUID

from pydantic import BaseModel, Field


class TileCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    criteria: Dict[str, Any] = Field(default_factory=dict)


class TileCreateResponse(BaseModel):
    id: UUID
    name: str
    criteria: Dict[str, Any]
    created_at: datetime

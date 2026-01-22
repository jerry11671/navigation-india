from datetime import datetime
from typing import Dict

from pydantic import BaseModel


class LiveStatsResponse(BaseModel):
    total_tickets: int
    by_status: Dict[str, int]
    by_severity: Dict[str, int]
    generated_at: datetime

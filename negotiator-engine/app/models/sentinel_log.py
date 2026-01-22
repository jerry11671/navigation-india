from __future__ import annotations

import json
from typing import Any, Dict

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def insert_sentinel_log_async(
    db: AsyncSession,
    *,
    user_id: str,
    violation_type: str,
    evidence_json: Dict[str, Any],
    action_taken: str,
) -> None:
    await db.execute(
        text(
            """
            INSERT INTO sentinel_logs (user_id, violation_type, evidence_json, action_taken)
            VALUES (:user_id, :violation_type, :evidence_json::jsonb, :action_taken)
            """
        ),
        {
            "user_id": user_id,
            "violation_type": violation_type,
            "evidence_json": json.dumps(evidence_json, default=str),
            "action_taken": action_taken,
        },
    )
    await db.commit()

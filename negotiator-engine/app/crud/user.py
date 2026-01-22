from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[Dict[str, Any]]:
    email = (email or "").strip().lower()
    if not email:
        return None

    result = await db.execute(
        text(
            """
            SELECT id, email, password, role, is_active, created_at
            FROM users
            WHERE lower(email) = :email
            LIMIT 1
            """
        ),
        {"email": email},
    )
    row = result.mappings().first()
    return dict(row) if row else None

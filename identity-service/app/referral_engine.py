from __future__ import annotations

import random
from typing import Optional

from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

BAD_WORDS = ["FUCK", "SHIT", "SCAM", "TEST", "ADMIN", "ROOT"]
CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class ReferralEngine:
    def __init__(self, db: AsyncSession, redis: Redis) -> None:
        self.db = db
        self.redis = redis

    async def mint_code(self, user_id: str, name: str) -> str:
        base = "".join(e for e in name if e.isalpha()).upper()[:4]
        if len(base) < 3:
            base = "USER"

        for bad in BAD_WORDS:
            if bad in base:
                base = "USER"
                break

        for _ in range(10):
            suffix = "".join(random.choices(CODE_CHARS, k=3))
            candidate = f"{base}{suffix}"

            locked = await self.redis.set(f"ref_lock:{candidate}", user_id, nx=True, ex=300)
            if not locked:
                continue

            try:
                await self.db.execute(
                    text("INSERT INTO referral_codes (code, user_id) VALUES (:c, :u)"),
                    {"c": candidate, "u": user_id},
                )
                await self.db.commit()
                return candidate
            except Exception:
                await self.db.rollback()
                continue

        return f"USER{random.randint(100000,999999)}"

    async def attribute_user(self, new_user_id: str, code: Optional[str]) -> str:
        if not code:
            return "ORGANIC"

        code = code.upper().strip()

        result = await self.db.execute(
            text("SELECT user_id FROM referral_codes WHERE code = :c"),
            {"c": code},
        )
        referrer = result.scalar()

        if not referrer:
            return "ORGANIC"
        if str(referrer) == str(new_user_id):
            return "SELF_REFERRAL_BLOCKED"

        try:
            await self.db.execute(
                text(
                    "INSERT INTO referral_attribution (new_user_id, referrer_user_id) VALUES (:n, :r)"
                ),
                {"n": new_user_id, "r": referrer},
            )
            await self.db.commit()
            return str(referrer)
        except Exception:
            await self.db.rollback()
            return "DUPLICATE_ENTRY"

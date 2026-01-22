from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, List, Optional

from loguru import logger

from app.core.connections import ConnectionManager
from app.models.sentinel_log import insert_sentinel_log_async


_SENTINEL_STREAM = "stream:sentinel"
_FROZEN_KEY_PREFIX = "sentinel:frozen:"
_FROZEN_TTL_SECONDS = 60 * 60 * 24 * 30


class Judge:
    def __init__(self, manager: Optional[ConnectionManager] = None) -> None:
        self._manager = manager or ConnectionManager()

    def compute_risk_score(self, findings: List[Dict[str, Any]]) -> int:
        score = 0
        for f in findings:
            try:
                score += int(f.get("score") or 0)
            except Exception:
                continue
        return max(0, min(100, score))

    async def evaluate(
        self,
        *,
        redis_client: Any,
        user_id: str,
        findings: List[Dict[str, Any]],
        event: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        try:
            risk_score = self.compute_risk_score(findings)
            if risk_score <= 80:
                return None

            actions = [
                {"action": "FREEZE_WALLET", "user_id": user_id},
                {"action": "REVOKE_PREMIUM", "user_id": user_id},
                {
                    "action": "NOTIFY_USER",
                    "user_id": user_id,
                    "message": "Account suspended for unusual activity.",
                },
            ]

            judgement = {
                "event_type": "SENTINEL_JUDGEMENT",
                "user_id": user_id,
                "risk_score": risk_score,
                "actions": actions,
                "findings": findings,
                "source_event": event,
            }

            await self._mark_frozen(redis_client, user_id)
            await self._publish(redis_client, judgement)
            await self._audit(user_id=user_id, judgement=judgement)

            return judgement
        except Exception as e:
            logger.error(f"sentinel judge error: {e}")
            return None

    async def _mark_frozen(self, redis_client: Any, user_id: str) -> None:
        key = f"{_FROZEN_KEY_PREFIX}{user_id}"
        await asyncio.to_thread(redis_client.set, key, "1", ex=_FROZEN_TTL_SECONDS)

    async def _publish(self, redis_client: Any, judgement: Dict[str, Any]) -> None:
        payload = json.dumps(judgement, default=str)
        fields = {
            "event_type": "SENTINEL_JUDGEMENT",
            "user_id": str(judgement.get("user_id") or ""),
            "payload": payload,
        }
        await asyncio.to_thread(redis_client.xadd, _SENTINEL_STREAM, fields)

    async def _audit(self, *, user_id: str, judgement: Dict[str, Any]) -> None:
        violation_types = sorted(
            {
                str(f.get("violation_type") or "")
                for f in (judgement.get("findings") or [])
                if str(f.get("violation_type") or "")
            }
        )
        violation_type = ",".join(violation_types) or "UNKNOWN"

        evidence_json = {
            "risk_score": judgement.get("risk_score"),
            "findings": judgement.get("findings"),
            "source_event": judgement.get("source_event"),
            "actions": judgement.get("actions"),
        }

        async with self._manager.get_db_sessionmaker()() as db:
            await insert_sentinel_log_async(
                db,
                user_id=user_id,
                violation_type=violation_type,
                evidence_json=evidence_json,
                action_taken="FREEZE_WALLET|REVOKE_PREMIUM|NOTIFY_USER",
            )

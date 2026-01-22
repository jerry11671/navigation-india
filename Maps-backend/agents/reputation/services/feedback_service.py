from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, Optional, Protocol

from agents.reputation.adapters.redis_stats import RedisTagManager
from agents.reputation.core.intelligence import BehavioralAnalyzer


@dataclass(frozen=True)
class FeedbackInput:
    ride_id: str
    driver_id: str
    passenger_id: str
    rating: int
    text: str
    primary_tag: Optional[str] = None

    passenger_historical_avg_rating: Optional[float] = None
    driver_consistency_score: Optional[float] = None


class FeedbackRepository(Protocol):
    async def save_feedback_fact(self, payload: Dict[str, Any]) -> int: ...

    async def upsert_driver_tag_stats(self, driver_id: str, tag_name: str) -> None: ...

    async def save_behavioral_signal(self, feedback_id: int, payload: Dict[str, Any]) -> None: ...


class FeedbackService:
    def __init__(
        self,
        *,
        repo: FeedbackRepository,
        analyzer: Optional[BehavioralAnalyzer] = None,
        redis_tags: Optional[RedisTagManager] = None,
    ):
        self._repo = repo
        self._analyzer = analyzer or BehavioralAnalyzer()
        self._redis_tags = redis_tags or RedisTagManager()

    async def process_feedback(self, feedback: FeedbackInput) -> Dict[str, Any]:
        analysis = self._analyzer.analyze(
            text=feedback.text,
            rating=feedback.rating,
            passenger_historical_avg_rating=feedback.passenger_historical_avg_rating,
            driver_consistency_score=feedback.driver_consistency_score,
        )

        fact_payload: Dict[str, Any] = {
            "ride_id": feedback.ride_id,
            "driver_id": feedback.driver_id,
            "passenger_id": feedback.passenger_id,
            "rating": int(feedback.rating),
            "sentiment_score": float(analysis.sentiment_score),
            "primary_emotion": analysis.primary_emotion.value,
            "credibility_score": float(analysis.credibility_score),
        }
        feedback_id = await self._repo.save_feedback_fact(fact_payload)

        signal_payload: Dict[str, Any] = {
            "intent_label": analysis.intent_label.value,
            "context_tags": analysis.context_tags,
            "credibility_score": float(analysis.credibility_score),
        }
        await self._repo.save_behavioral_signal(feedback_id, signal_payload)

        if feedback.primary_tag:
            sentiment_bucket = "positive" if analysis.sentiment_score >= 0 else "negative"
            asyncio.create_task(self._async_update_tags(feedback.driver_id, feedback.primary_tag, sentiment_bucket))

        return {
            "feedback_id": feedback_id,
            "sentiment_score": analysis.sentiment_score,
            "primary_emotion": analysis.primary_emotion.value,
            "intent_label": analysis.intent_label.value,
            "credibility_score": analysis.credibility_score,
            "context_tags": analysis.context_tags,
        }

    async def _async_update_tags(self, driver_id: str, tag_name: str, sentiment: str) -> None:
        try:
            self._redis_tags.increment_tag(driver_id, tag_name, sentiment)
        except Exception:
            # fire-and-forget: analytics must not break request path
            return

        try:
            await self._repo.upsert_driver_tag_stats(driver_id, tag_name)
        except Exception:
            return

from __future__ import annotations

import uuid
from enum import Enum
from typing import Any, Dict, Optional


try:
    from sqlalchemy import (
        BigInteger,
        DateTime,
        Float,
        ForeignKey,
        Integer,
        SmallInteger,
        String,
        UniqueConstraint,
        func,
    )
    from sqlalchemy.dialects.postgresql import JSONB, UUID
    from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
    _SQLALCHEMY_AVAILABLE = True
except ImportError:  # pragma: no cover
    _SQLALCHEMY_AVAILABLE = False


class PrimaryEmotion(str, Enum):
    ANGER = "ANGER"
    JOY = "JOY"
    TRUST = "TRUST"
    FEAR = "FEAR"
    SADNESS = "SADNESS"
    DISGUST = "DISGUST"


class IntentLabel(str, Enum):
    CHURN_RISK = "CHURN_RISK"
    SUPPORT_REQUEST = "SUPPORT_REQUEST"
    PRAISE = "PRAISE"
    NEUTRAL = "NEUTRAL"


if not _SQLALCHEMY_AVAILABLE:

    class Base:  # type: ignore
        pass


    class FeedbackFact:  # type: ignore
        def __init__(self, *args: Any, **kwargs: Any):
            raise ImportError("sqlalchemy is required for agents.reputation.domain.models")


    class DriverTagStats:  # type: ignore
        def __init__(self, *args: Any, **kwargs: Any):
            raise ImportError("sqlalchemy is required for agents.reputation.domain.models")


    class BehavioralSignal:  # type: ignore
        def __init__(self, *args: Any, **kwargs: Any):
            raise ImportError("sqlalchemy is required for agents.reputation.domain.models")


else:

    class Base(DeclarativeBase):
        pass


    # NOTE: For high query performance at scale, partition FeedbackFact by created_at (monthly).
    class FeedbackFact(Base):
        __tablename__ = "feedback_facts"

        id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

        ride_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True, nullable=False)
        driver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True, nullable=False)
        passenger_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

        rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
        sentiment_score: Mapped[float] = mapped_column(Float, nullable=False)
        primary_emotion: Mapped[str] = mapped_column(String(16), nullable=False)

        credibility_score: Mapped[float] = mapped_column(Float, nullable=False)

        created_at: Mapped[Any] = mapped_column(
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
        )

        behavioral_signal: Mapped[Optional["BehavioralSignal"]] = relationship(
            "BehavioralSignal",
            back_populates="feedback",
            uselist=False,
            cascade="all, delete-orphan",
        )


    class DriverTagStats(Base):
        __tablename__ = "driver_tag_aggregates"

        driver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
        tag_name: Mapped[str] = mapped_column(String(64), primary_key=True)

        count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
        last_received_at: Mapped[Any] = mapped_column(
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
        )


    class BehavioralSignal(Base):
        __tablename__ = "behavioral_signals"

        feedback_id: Mapped[int] = mapped_column(
            BigInteger,
            ForeignKey("feedback_facts.id", ondelete="CASCADE"),
            primary_key=True,
        )

        intent_label: Mapped[str] = mapped_column(String(32), nullable=False)
        context_tags: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
        credibility_score: Mapped[float] = mapped_column(Float, nullable=False)

        feedback: Mapped[FeedbackFact] = relationship("FeedbackFact", back_populates="behavioral_signal")

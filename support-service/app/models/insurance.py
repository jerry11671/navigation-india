from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Optional

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Numeric, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ClaimStatus(str, Enum):
    OPEN = "OPEN"
    VERIFIED = "VERIFIED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PAID = "PAID"


class InsurancePolicy(Base):
    __tablename__ = "insurance_policies"

    policy_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_name: Mapped[str] = mapped_column(String(length=128), nullable=False)
    coverage_cap: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    api_config: Mapped[str] = mapped_column(Text(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class IncidentReport(Base):
    __tablename__ = "incident_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ride_id: Mapped[str] = mapped_column(String(length=128), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(length=32), nullable=False)
    gps_location: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    evidence_urls: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    status: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
        default="OPEN",
        server_default=text("'OPEN'"),
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    claim_case: Mapped[Optional["ClaimCase"]] = relationship("ClaimCase", back_populates="incident", uselist=False)


class ClaimCase(Base):
    __tablename__ = "claim_cases"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("incident_reports.id"),
        nullable=False,
        unique=True,
    )

    status: Mapped[ClaimStatus] = mapped_column(
        SAEnum(ClaimStatus, name="claim_status"),
        nullable=False,
        default=ClaimStatus.OPEN,
        server_default=text("'OPEN'"),
        index=True,
    )

    l2_verifier_id: Mapped[Optional[str]] = mapped_column(String(length=128), nullable=True)
    l2_decision_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    l3_approver_id: Mapped[Optional[str]] = mapped_column(String(length=128), nullable=True)
    l3_decision_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    payout_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    incident: Mapped["IncidentReport"] = relationship("IncidentReport", back_populates="claim_case")

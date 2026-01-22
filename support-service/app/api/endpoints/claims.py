from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import AuthContext, require_authenticated, require_l2_verifier, require_l3_adjudicator
from app.models.insurance import ClaimCase, ClaimStatus, IncidentReport

router = APIRouter()


class IncidentCreateRequest(BaseModel):
    ride_id: str = Field(min_length=1, max_length=128)
    severity: str = Field(min_length=1, max_length=32)
    gps_location: dict[str, Any] = Field(default_factory=dict)
    evidence_urls: list[str] = Field(default_factory=list)


class IncidentCreateResponse(BaseModel):
    incident_id: UUID
    claim_id: UUID
    claim_status: str
    created_at: datetime


class ClaimVerifyRequest(BaseModel):
    decision: str = Field(description="VERIFIED or REJECTED")


class ClaimApproveRequest(BaseModel):
    payout_amount: Decimal = Field(gt=Decimal("0"))


class ClaimActionResponse(BaseModel):
    id: UUID
    incident_id: UUID
    status: str
    l2_verifier_id: Optional[str] = None
    l2_decision_time: Optional[datetime] = None
    l3_approver_id: Optional[str] = None
    l3_decision_time: Optional[datetime] = None
    payout_amount: Optional[Decimal] = None


class DashboardClaimPoint(BaseModel):
    claim_id: UUID
    incident_id: UUID
    ride_id: str
    severity: str
    status: str
    gps_location: dict[str, Any]
    evidence_count: int
    created_at: datetime


class ClaimsDashboardResponse(BaseModel):
    total: int
    items: list[DashboardClaimPoint]


@router.post("/incidents", response_model=IncidentCreateResponse)
async def create_incident(
    payload: IncidentCreateRequest,
    _: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> IncidentCreateResponse:
    incident = IncidentReport(
        ride_id=payload.ride_id,
        severity=payload.severity.strip().upper(),
        gps_location=payload.gps_location or {},
        evidence_urls=[u for u in (payload.evidence_urls or []) if str(u).strip()],
        status="OPEN",
    )

    claim = ClaimCase(
        incident=incident,
        status=ClaimStatus.OPEN,
    )

    db.add(incident)
    db.add(claim)

    await db.commit()
    await db.refresh(incident)
    await db.refresh(claim)

    return IncidentCreateResponse(
        incident_id=incident.id,
        claim_id=claim.id,
        claim_status=claim.status.value,
        created_at=incident.created_at,
    )


@router.get("/claims/dashboard", response_model=ClaimsDashboardResponse)
async def claims_dashboard(
    _: AuthContext = Depends(require_l2_verifier),
    db: AsyncSession = Depends(get_db),
) -> ClaimsDashboardResponse:
    stmt = (
        select(ClaimCase, IncidentReport)
        .join(IncidentReport, ClaimCase.incident_id == IncidentReport.id)
        .order_by(ClaimCase.created_at.desc())
        .limit(500)
    )

    result = await db.execute(stmt)
    rows = result.all()

    items: list[DashboardClaimPoint] = []

    for claim, incident in rows:
        evidence_urls = incident.evidence_urls or []
        evidence_count = len([u for u in evidence_urls if str(u).strip()])

        items.append(
            DashboardClaimPoint(
                claim_id=claim.id,
                incident_id=incident.id,
                ride_id=incident.ride_id,
                severity=incident.severity,
                status=claim.status.value,
                gps_location=incident.gps_location or {},
                evidence_count=evidence_count,
                created_at=incident.created_at,
            )
        )

    return ClaimsDashboardResponse(total=len(items), items=items)


@router.post("/claims/{claim_id}/verify", response_model=ClaimActionResponse)
async def verify_claim(
    claim_id: UUID,
    payload: ClaimVerifyRequest,
    ctx: AuthContext = Depends(require_l2_verifier),
    db: AsyncSession = Depends(get_db),
) -> ClaimActionResponse:
    claim = await db.get(ClaimCase, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    if claim.status not in {ClaimStatus.OPEN}:
        raise HTTPException(status_code=409, detail="Claim is not in a verifiable state")

    decision = (payload.decision or "").strip().upper()
    if decision == ClaimStatus.VERIFIED.value:
        claim.status = ClaimStatus.VERIFIED
    elif decision == ClaimStatus.REJECTED.value:
        claim.status = ClaimStatus.REJECTED
    else:
        raise HTTPException(status_code=400, detail="decision must be VERIFIED or REJECTED")

    claim.l2_verifier_id = ctx.subject
    claim.l2_decision_time = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(claim)

    return ClaimActionResponse(
        id=claim.id,
        incident_id=claim.incident_id,
        status=claim.status.value,
        l2_verifier_id=claim.l2_verifier_id,
        l2_decision_time=claim.l2_decision_time,
        l3_approver_id=claim.l3_approver_id,
        l3_decision_time=claim.l3_decision_time,
        payout_amount=claim.payout_amount,
    )


@router.post("/claims/{claim_id}/approve", response_model=ClaimActionResponse)
async def approve_claim(
    claim_id: UUID,
    payload: ClaimApproveRequest,
    ctx: AuthContext = Depends(require_l3_adjudicator),
    db: AsyncSession = Depends(get_db),
) -> ClaimActionResponse:
    claim = await db.get(ClaimCase, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    if claim.status != ClaimStatus.VERIFIED:
        raise HTTPException(status_code=409, detail="Claim must be VERIFIED before approval")

    claim.status = ClaimStatus.APPROVED
    claim.payout_amount = payload.payout_amount
    claim.l3_approver_id = ctx.subject
    claim.l3_decision_time = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(claim)

    return ClaimActionResponse(
        id=claim.id,
        incident_id=claim.incident_id,
        status=claim.status.value,
        l2_verifier_id=claim.l2_verifier_id,
        l2_decision_time=claim.l2_decision_time,
        l3_approver_id=claim.l3_approver_id,
        l3_decision_time=claim.l3_decision_time,
        payout_amount=claim.payout_amount,
    )

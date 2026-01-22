from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class NexusDataError(Exception):
    pass


class FareTrace(BaseModel):
    source: str
    shadow: bool = False
    reason: Optional[str] = None


class FareVehicle(BaseModel):
    vehicle_type: str
    pricing_model: str
    hourly_rate: Optional[float] = None
    billed_hours: Optional[float] = None
    confirmed_time: bool = False
    min_shift_hours: Optional[float] = None
    proposed_fare: Optional[float] = None


class FarePricing(BaseModel):
    base_fare: float = Field(..., ge=0)
    safety_fee: float = Field(..., ge=0)
    insurance_fee: float = Field(..., ge=0)
    gst_percent: float = Field(..., ge=0)
    gst_amount: float = Field(..., ge=0)
    total: float = Field(..., ge=0)


class FareFinance(BaseModel):
    commission_percent: float = Field(..., ge=0)
    commission_amount: float = Field(..., ge=0)


class FareEstimate(BaseModel):
    trace_id: str
    trace: FareTrace
    vehicle: FareVehicle
    pricing: FarePricing
    finance: FareFinance
    raw: Optional[dict[str, Any]] = None

    @property
    def total(self) -> float:
        return float(self.pricing.total)


class PaymentInstruction(BaseModel):
    trace: FareTrace
    vehicle: FareVehicle
    pricing: FarePricing
    finance: FareFinance


class SignedVerdict(BaseModel):
    trace_id: str
    final: PaymentInstruction
    signature: str = Field(..., min_length=1)
    algorithm: str = "HMAC-SHA256"


class PayoutRecord(BaseModel):
    idempotency_key: str = Field(..., min_length=1)
    beneficiary_id: str = Field(..., min_length=1)
    amount: float = Field(..., ge=0)
    status: str = Field(..., min_length=1)

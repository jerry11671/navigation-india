from __future__ import annotations

import asyncio
import json
import time
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.connections import ConnectionManager
from app.core.events import STREAM_RIDES, STREAM_SENSES, STREAM_WALLET


def _utc_now_ms() -> int:
    return int(time.time() * 1000)


def _coerce_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


RideEventType = Literal[
    "RIDE_REQUEST",
    "RIDE_MATCHED",
    "RIDE_STARTED",
    "RIDE_COMPLETED",
    "RIDE_CANCELLED",
]

WalletEventType = Literal[
    "WALLET_DEBIT",
    "WALLET_CREDIT",
    "WALLET_PAYOUT",
    "WALLET_PENALTY",
]

SenseEventType = Literal[
    "SENSE_GPS",
    "SENSE_TELEMETRY",
    "SENSE_G_FORCE",
]


class _RideEventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ride_id: str = Field(min_length=1)
    event_type: RideEventType

    rider_id: Optional[str] = None
    driver_id: Optional[str] = None
    trace_id: Optional[str] = None

    timestamp_ms: Optional[int] = None
    payload: Optional[Dict[str, Any]] = None

    @field_validator("ride_id", "rider_id", "driver_id", "trace_id", mode="before")
    @classmethod
    def _normalize_str(cls, v: Any) -> Any:
        if v is None:
            return None
        s = str(v).strip()
        return s or None

    @field_validator("event_type", mode="before")
    @classmethod
    def _normalize_event_type(cls, v: Any) -> Any:
        if v is None:
            return v
        return str(v).strip().upper()

    @field_validator("timestamp_ms", mode="before")
    @classmethod
    def _normalize_timestamp_ms(cls, v: Any) -> Any:
        if v is None:
            return None
        try:
            return int(float(v))
        except Exception:
            return None

    @model_validator(mode="after")
    def _validate(self) -> "_RideEventIn":
        if not self.rider_id and not self.driver_id:
            raise ValueError("rider_id or driver_id is required")
        if self.event_type == "RIDE_REQUEST" and not self.rider_id:
            raise ValueError("rider_id is required for RIDE_REQUEST")
        if self.event_type == "RIDE_MATCHED" and (not self.rider_id or not self.driver_id):
            raise ValueError("rider_id and driver_id are required for RIDE_MATCHED")
        return self


class _WalletEventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1)
    event_type: WalletEventType

    amount: Optional[Any] = None
    reference_id: Optional[str] = None
    ride_uuid: Optional[str] = None
    user_type: Optional[str] = None

    timestamp_ms: Optional[int] = None
    payload: Optional[Dict[str, Any]] = None

    @field_validator("user_id", "reference_id", "ride_uuid", mode="before")
    @classmethod
    def _normalize_str(cls, v: Any) -> Any:
        if v is None:
            return None
        s = str(v).strip()
        return s or None

    @field_validator("user_type", mode="before")
    @classmethod
    def _normalize_user_type(cls, v: Any) -> Any:
        if v is None:
            return None
        s = str(v).strip().upper()
        return s or None

    @field_validator("event_type", mode="before")
    @classmethod
    def _normalize_event_type(cls, v: Any) -> Any:
        if v is None:
            return v
        return str(v).strip().upper()

    @field_validator("timestamp_ms", mode="before")
    @classmethod
    def _normalize_timestamp_ms(cls, v: Any) -> Any:
        if v is None:
            return None
        try:
            return int(float(v))
        except Exception:
            return None

    @model_validator(mode="after")
    def _validate(self) -> "_WalletEventIn":
        if self.amount is None:
            raise ValueError("amount is required")
        if self.event_type == "WALLET_CREDIT" and not self.reference_id:
            raise ValueError("reference_id is required for WALLET_CREDIT")
        return self


class _SenseEventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1)
    event_type: SenseEventType
    payload: Optional[Dict[str, Any]] = None
    timestamp_ms: Optional[int] = None

    @field_validator("user_id", mode="before")
    @classmethod
    def _normalize_user_id(cls, v: Any) -> Any:
        if v is None:
            return None
        s = str(v).strip()
        return s or None

    @field_validator("event_type", mode="before")
    @classmethod
    def _normalize_event_type(cls, v: Any) -> Any:
        if v is None:
            return v
        return str(v).strip().upper()

    @field_validator("timestamp_ms", mode="before")
    @classmethod
    def _normalize_timestamp_ms(cls, v: Any) -> Any:
        if v is None:
            return None
        try:
            return int(float(v))
        except Exception:
            return None

    @model_validator(mode="after")
    def _validate(self) -> "_SenseEventIn":
        if self.event_type == "SENSE_GPS":
            payload = self.payload or {}
            loc = payload.get("location")
            if not isinstance(loc, dict):
                raise ValueError("payload.location is required for SENSE_GPS")
            if loc.get("lat") is None or loc.get("lon") is None:
                raise ValueError("payload.location.lat and payload.location.lon are required for SENSE_GPS")
        return self


@dataclass(frozen=True)
class StreamEmitResult:
    ok: bool
    stream: str
    entry_id: Optional[str] = None
    error: Optional[str] = None


class EventProducer:
    """Emit canonical Nervous System events to Redis Streams.

    Events are stored as stream fields (Redis stream entry hash) with a standard envelope.

    Envelope keys are intentionally aligned with Sentinel Watchtower expectations:
    - `event_type` (or `type`/`kind` fallbacks)
    - actor identifiers (`user_id`, `rider_id`, `driver_id`, ...)
    - `timestamp_ms`
    - `payload` as JSON string

    Extra metadata is included for traceability:
    - `event_id` (uuid4 hex)
    - `version` (schema version)
    """

    def __init__(
        self,
        manager: Optional[ConnectionManager] = None,
        *,
        maxlen: int = 10_000,
        approximate: bool = True,
        schema_version: int = 1,
    ) -> None:
        self._manager = manager or ConnectionManager()
        self._maxlen = int(maxlen)
        self._approximate = bool(approximate)
        self._schema_version = int(schema_version)

    async def publish_ride_event(
        self,
        *,
        ride_id: str,
        event_type: str,
        payload: Optional[Dict[str, Any]] = None,
        rider_id: Optional[str] = None,
        driver_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        timestamp_ms: Optional[int] = None,
    ) -> StreamEmitResult:
        event = _RideEventIn(
            ride_id=ride_id,
            event_type=event_type,
            payload=payload,
            rider_id=rider_id,
            driver_id=driver_id,
            trace_id=trace_id,
            timestamp_ms=timestamp_ms,
        )

        fields: Dict[str, Any] = {
            "event_type": _coerce_str(event.event_type).strip().upper(),
            "auction_id": _coerce_str(event.ride_id).strip(),
            "ride_id": _coerce_str(event.ride_id).strip(),
        }
        if event.rider_id:
            fields["rider_id"] = _coerce_str(event.rider_id).strip()
        if event.driver_id:
            fields["driver_id"] = _coerce_str(event.driver_id).strip()
        if event.trace_id:
            fields["trace_id"] = _coerce_str(event.trace_id).strip()
        return await self._emit(stream=STREAM_RIDES, fields=fields, payload=event.payload, timestamp_ms=event.timestamp_ms)

    async def publish_wallet_event(
        self,
        *,
        user_id: str,
        event_type: str,
        amount: Optional[Any] = None,
        payload: Optional[Dict[str, Any]] = None,
        reference_id: Optional[str] = None,
        ride_uuid: Optional[str] = None,
        user_type: Optional[str] = None,
        timestamp_ms: Optional[int] = None,
    ) -> StreamEmitResult:
        event = _WalletEventIn(
            user_id=user_id,
            event_type=event_type,
            amount=amount,
            payload=payload,
            reference_id=reference_id,
            ride_uuid=ride_uuid,
            user_type=user_type,
            timestamp_ms=timestamp_ms,
        )

        fields: Dict[str, Any] = {
            "event_type": _coerce_str(event.event_type).strip().upper(),
            "user_id": _coerce_str(event.user_id).strip(),
        }
        if event.amount is not None:
            fields["amount"] = _coerce_str(event.amount)
        if event.reference_id:
            fields["reference_id"] = _coerce_str(event.reference_id).strip()
        if event.ride_uuid:
            fields["ride_uuid"] = _coerce_str(event.ride_uuid).strip()
        if event.user_type:
            fields["user_type"] = _coerce_str(event.user_type).strip().upper()
        return await self._emit(stream=STREAM_WALLET, fields=fields, payload=event.payload, timestamp_ms=event.timestamp_ms)

    async def publish_sense_event(
        self,
        *,
        user_id: str,
        event_type: str,
        payload: Optional[Dict[str, Any]] = None,
        timestamp_ms: Optional[int] = None,
    ) -> StreamEmitResult:
        event = _SenseEventIn(
            user_id=user_id,
            event_type=event_type,
            payload=payload,
            timestamp_ms=timestamp_ms,
        )

        fields: Dict[str, Any] = {
            "event_type": _coerce_str(event.event_type).strip().upper(),
            "user_id": _coerce_str(event.user_id).strip(),
        }
        return await self._emit(stream=STREAM_SENSES, fields=fields, payload=event.payload, timestamp_ms=event.timestamp_ms)

    async def emit_ride_event(
        self,
        *,
        ride_id: str,
        event_type: str,
        payload: Optional[Dict[str, Any]] = None,
        rider_id: Optional[str] = None,
        driver_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        timestamp_ms: Optional[int] = None,
    ) -> StreamEmitResult:
        fields: Dict[str, Any] = {
            "event_type": _coerce_str(event_type).strip().upper(),
            "auction_id": _coerce_str(ride_id).strip(),
            "ride_id": _coerce_str(ride_id).strip(),
        }
        if rider_id:
            fields["rider_id"] = _coerce_str(rider_id).strip()
        if driver_id:
            fields["driver_id"] = _coerce_str(driver_id).strip()
        if trace_id:
            fields["trace_id"] = _coerce_str(trace_id).strip()
        return await self.publish_ride_event(
            ride_id=ride_id,
            event_type=event_type,
            payload=payload,
            rider_id=rider_id,
            driver_id=driver_id,
            trace_id=trace_id,
            timestamp_ms=timestamp_ms,
        )

    async def emit_wallet_event(
        self,
        *,
        user_id: str,
        event_type: str,
        amount: Optional[Any] = None,
        payload: Optional[Dict[str, Any]] = None,
        reference_id: Optional[str] = None,
        ride_uuid: Optional[str] = None,
        user_type: Optional[str] = None,
        timestamp_ms: Optional[int] = None,
    ) -> StreamEmitResult:
        fields: Dict[str, Any] = {
            "event_type": _coerce_str(event_type).strip().upper(),
            "user_id": _coerce_str(user_id).strip(),
        }
        if amount is not None:
            fields["amount"] = _coerce_str(amount)
        if reference_id:
            fields["reference_id"] = _coerce_str(reference_id).strip()
        if ride_uuid:
            fields["ride_uuid"] = _coerce_str(ride_uuid).strip()
        if user_type:
            fields["user_type"] = _coerce_str(user_type).strip().upper()
        return await self.publish_wallet_event(
            user_id=user_id,
            event_type=event_type,
            amount=amount,
            payload=payload,
            reference_id=reference_id,
            ride_uuid=ride_uuid,
            user_type=user_type,
            timestamp_ms=timestamp_ms,
        )

    async def emit_sense_event(
        self,
        *,
        user_id: str,
        event_type: str,
        payload: Optional[Dict[str, Any]] = None,
        timestamp_ms: Optional[int] = None,
    ) -> StreamEmitResult:
        fields: Dict[str, Any] = {
            "event_type": _coerce_str(event_type).strip().upper(),
            "user_id": _coerce_str(user_id).strip(),
        }
        return await self.publish_sense_event(
            user_id=user_id,
            event_type=event_type,
            payload=payload,
            timestamp_ms=timestamp_ms,
        )

    async def _emit(
        self,
        *,
        stream: str,
        fields: Dict[str, Any],
        payload: Optional[Dict[str, Any]],
        timestamp_ms: Optional[int],
    ) -> StreamEmitResult:
        event_id = uuid.uuid4().hex
        ts_ms = int(timestamp_ms) if timestamp_ms is not None else _utc_now_ms()

        to_write: Dict[str, Any] = dict(fields)
        to_write.setdefault("event_id", event_id)
        to_write.setdefault("version", str(self._schema_version))
        to_write.setdefault("timestamp_ms", str(ts_ms))

        if payload is not None:
            to_write["payload"] = json.dumps(payload, ensure_ascii=False, default=str)

        def _do() -> str:
            redis_client = self._manager.get_redis_client()
            return redis_client.xadd(
                stream,
                to_write,
                maxlen=self._maxlen,
                approximate=self._approximate,
            )

        try:
            entry_id = await asyncio.to_thread(_do)
            return StreamEmitResult(ok=True, stream=stream, entry_id=str(entry_id))
        except Exception as exc:
            return StreamEmitResult(ok=False, stream=stream, error=str(exc))

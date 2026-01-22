"""
Telemetry Endpoint - Rider Context Ingestion

Accepts real-time telemetry data from rider devices:
- Battery level
- Network quality/latency
- App state (foreground, open duration)
- Device info
- Location accuracy

This data feeds into the Quantum Feature Vector for:
- Urgency detection (low battery = more likely to accept)
- Reliability scoring (poor network = adjust timeout)
- Fraud detection (device fingerprinting)
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from app.brain.schemas import NetworkQuality
from app.core.connections import ConnectionManager
from app.core.nervous_system import EventProducer


class DeviceTelemetry(BaseModel):
    """Device-level telemetry from rider app."""
    device_os: str = Field(default="unknown")
    device_model: str = Field(default="unknown")
    os_version: str = Field(default="unknown")
    app_version: str = Field(default="unknown")
    screen_dpi: int = Field(default=320, ge=1)
    device_id: Optional[str] = Field(default=None)


class NetworkTelemetry(BaseModel):
    """Network state telemetry."""
    network_type: str = Field(default="unknown")
    network_quality: NetworkQuality = Field(default=NetworkQuality.GOOD)
    latency_ms: int = Field(default=100, ge=0, le=30000)
    download_speed_mbps: Optional[float] = Field(default=None, ge=0.0)
    carrier: Optional[str] = Field(default=None)
    is_roaming: bool = Field(default=False)


class AppStateTelemetry(BaseModel):
    """App state telemetry."""
    app_foreground: bool = Field(default=True)
    app_open_duration_s: float = Field(default=0.0, ge=0.0)
    screens_visited: List[str] = Field(default_factory=list)
    last_interaction_s_ago: float = Field(default=0.0, ge=0.0)
    notification_enabled: bool = Field(default=True)
    location_permission: str = Field(default="unknown")


class BatteryTelemetry(BaseModel):
    """Battery state telemetry."""
    battery_percent: float = Field(default=100.0, ge=0.0, le=100.0)
    is_charging: bool = Field(default=False)
    battery_health: str = Field(default="good")
    power_save_mode: bool = Field(default=False)


class LocationTelemetry(BaseModel):
    """Location accuracy telemetry."""
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    accuracy_m: float = Field(default=10.0, ge=0.0)
    altitude_m: Optional[float] = Field(default=None)
    speed_mps: Optional[float] = Field(default=None, ge=0.0)
    heading: Optional[float] = Field(default=None, ge=0.0, le=360.0)
    location_age_s: float = Field(default=0.0, ge=0.0)
    provider: str = Field(default="gps")


class RiderTelemetryPayload(BaseModel):
    """
    Complete rider telemetry payload.
    
    Sent periodically from rider app to update context vector.
    """
    user_id: str = Field(min_length=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    device: DeviceTelemetry = Field(default_factory=DeviceTelemetry)
    network: NetworkTelemetry = Field(default_factory=NetworkTelemetry)
    app_state: AppStateTelemetry = Field(default_factory=AppStateTelemetry)
    battery: BatteryTelemetry = Field(default_factory=BatteryTelemetry)
    location: Optional[LocationTelemetry] = Field(default=None)
    
    session_id: Optional[str] = Field(default=None)
    trace_id: Optional[str] = Field(default=None)
    
    custom_data: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp", mode="before")
    @classmethod
    def _parse_timestamp(cls, v: Any) -> datetime:
        if v is None:
            return datetime.now(timezone.utc)
        if isinstance(v, datetime):
            return v
        if isinstance(v, str):
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                return datetime.now(timezone.utc)
        if isinstance(v, (int, float)):
            return datetime.fromtimestamp(v, tz=timezone.utc)
        return datetime.now(timezone.utc)


class TelemetryResponse(BaseModel):
    """Response after telemetry ingestion."""
    status: str = Field(default="ok")
    user_id: str
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    features_updated: int = Field(default=0)
    warnings: List[str] = Field(default_factory=list)


class TelemetryStore:
    """
    In-memory telemetry store with TTL.
    
    For production, replace with Redis or similar.
    Thread-safe via simple dict operations.
    """
    
    TTL_SECONDS = 300
    
    def __init__(self):
        self._store: Dict[str, RiderTelemetryPayload] = {}
        self._timestamps: Dict[str, datetime] = {}
    
    def upsert(self, payload: RiderTelemetryPayload) -> TelemetryResponse:
        """Store or update telemetry for a user."""
        user_id = payload.user_id
        now = datetime.now(timezone.utc)
        
        self._store[user_id] = payload
        self._timestamps[user_id] = now
        
        self._cleanup_expired(now)
        
        features_updated = self._count_features(payload)
        
        warnings = []
        if payload.battery.battery_percent < 15.0:
            warnings.append("low_battery")
        if payload.network.network_quality.value < NetworkQuality.FAIR.value:
            warnings.append("poor_network")
        if payload.location and payload.location.accuracy_m > 100:
            warnings.append("low_location_accuracy")

        if payload.location is not None:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop is not None:
                try:
                    ts_ms = int(payload.timestamp.timestamp() * 1000)
                except Exception:
                    ts_ms = int(now.timestamp() * 1000)

                sense_payload: Dict[str, Any] = {
                    "location": payload.location.model_dump(),
                    "device": payload.device.model_dump(),
                    "network": payload.network.model_dump(),
                    "app_state": payload.app_state.model_dump(),
                    "battery": payload.battery.model_dump(),
                }
                if payload.session_id is not None:
                    sense_payload["session_id"] = payload.session_id
                if payload.trace_id is not None:
                    sense_payload["trace_id"] = payload.trace_id

                producer = EventProducer(ConnectionManager())
                loop.create_task(
                    producer.publish_sense_event(
                        user_id=user_id,
                        event_type="SENSE_GPS",
                        payload=sense_payload,
                        timestamp_ms=ts_ms,
                    )
                )

        return TelemetryResponse(
            status="ok",
            user_id=user_id,
            received_at=now,
            features_updated=features_updated,
            warnings=warnings,
        )
    
    def get(self, user_id: str) -> Optional[RiderTelemetryPayload]:
        """Get latest telemetry for a user."""
        now = datetime.now(timezone.utc)
        ts = self._timestamps.get(user_id)
        
        if ts is None:
            return None
        
        age_seconds = (now - ts).total_seconds()
        if age_seconds > self.TTL_SECONDS:
            self._store.pop(user_id, None)
            self._timestamps.pop(user_id, None)
            return None
        
        return self._store.get(user_id)
    
    def get_urgency_signal(self, user_id: str) -> float:
        """
        Compute urgency signal from telemetry.
        
        High urgency = more likely to accept any offer quickly.
        Factors: low battery, poor network, long app open time.
        """
        payload = self.get(user_id)
        if payload is None:
            return 0.0
        
        urgency = 0.0
        
        battery = payload.battery.battery_percent
        if battery < 10:
            urgency += 0.4
        elif battery < 20:
            urgency += 0.25
        elif battery < 30:
            urgency += 0.1
        
        if payload.network.network_quality.value <= NetworkQuality.POOR.value:
            urgency += 0.2
        
        app_open = payload.app_state.app_open_duration_s
        if app_open > 120:
            urgency += 0.2
        elif app_open > 60:
            urgency += 0.1
        
        if payload.battery.power_save_mode:
            urgency += 0.1
        
        return min(1.0, urgency)
    
    def _count_features(self, payload: RiderTelemetryPayload) -> int:
        """Count non-default feature values."""
        count = 0
        if payload.battery.battery_percent != 100.0:
            count += 1
        if payload.network.network_quality != NetworkQuality.GOOD:
            count += 1
        if payload.network.latency_ms != 100:
            count += 1
        if payload.app_state.app_open_duration_s > 0:
            count += 1
        if payload.location is not None:
            count += 4
        return count
    
    def _cleanup_expired(self, now: datetime) -> None:
        """Remove expired entries (lazy cleanup)."""
        expired = []
        for user_id, ts in self._timestamps.items():
            if (now - ts).total_seconds() > self.TTL_SECONDS:
                expired.append(user_id)
        
        for user_id in expired:
            self._store.pop(user_id, None)
            self._timestamps.pop(user_id, None)


_telemetry_store = TelemetryStore()


def ingest_telemetry(payload: RiderTelemetryPayload) -> TelemetryResponse:
    """Module-level function to ingest telemetry."""
    return _telemetry_store.upsert(payload)


def get_rider_telemetry(user_id: str) -> Optional[RiderTelemetryPayload]:
    """Module-level function to get rider telemetry."""
    return _telemetry_store.get(user_id)


def get_urgency_signal(user_id: str) -> float:
    """Module-level function to get urgency signal."""
    return _telemetry_store.get_urgency_signal(user_id)

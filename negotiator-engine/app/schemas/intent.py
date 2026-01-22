from __future__ import annotations

import math
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


def _haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


class Location(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    address: Optional[str] = None

    @field_validator("lat", "lon")
    @classmethod
    def _finite_coordinate(cls, value: float) -> float:
        value_f = float(value)
        if not math.isfinite(value_f):
            raise ValueError("Coordinate must be finite")
        return value_f

    @field_validator("address")
    @classmethod
    def _normalize_address(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        trimmed = str(value).strip()
        return trimmed if trimmed else None


class RideIntentRequest(BaseModel):
    origin: Location
    dest: Location
    auto_bid: bool = False

    @model_validator(mode="after")
    def _validate_trip(self) -> "RideIntentRequest":
        origin = self.origin
        dest = self.dest

        if abs(float(origin.lat) - float(dest.lat)) < 1e-6 and abs(float(origin.lon) - float(dest.lon)) < 1e-6:
            raise ValueError("Destination must differ from origin")

        dist_m = _haversine_distance_m(float(origin.lat), float(origin.lon), float(dest.lat), float(dest.lon))
        if dist_m < 100.0:
            raise ValueError("Trip distance must be at least 100m")

        return self


class RideIntentResponse(BaseModel):
    auction_id: str
    websocket_url: str
    expires_at: datetime

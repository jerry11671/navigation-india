from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.core.config import settings
from app.core.connections import ConnectionManager


router = APIRouter(prefix="/manifest", tags=["manifest"])
manager = ConnectionManager()


class ManifestStop(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    timestamp_ms: int = Field(ge=0)


class DailyManifestIn(BaseModel):
    driver_id: str = Field(min_length=1)
    valid_from: datetime
    valid_until: datetime
    stops: List[ManifestStop] = Field(min_length=2)


def _haversine_km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    r = 6371.0
    phi1 = math.radians(a_lat)
    phi2 = math.radians(b_lat)
    d_phi = math.radians(b_lat - a_lat)
    d_lam = math.radians(b_lon - a_lon)

    h = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(h)))


def _stops_hash(stops: List[ManifestStop]) -> str:
    normalized = [
        {
            "lat": round(float(s.lat), 6),
            "lon": round(float(s.lon), 6),
            "timestamp_ms": int(s.timestamp_ms),
        }
        for s in stops
    ]
    payload = json.dumps(normalized, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


async def _validate_stop_address(lat: float, lon: float) -> None:
    token = (settings.MAPBOX_ACCESS_TOKEN or "").strip()
    if not token:
        raise HTTPException(status_code=503, detail="MAPBOX_ACCESS_TOKEN not configured")

    url = f"{settings.MAPBOX_BASE_URL.rstrip('/')}/geocoding/v5/mapbox.places/{lon},{lat}.json"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params={"access_token": token, "limit": 1}, timeout=10.0)
        resp.raise_for_status()
        data = resp.json() or {}

    features = data.get("features")
    if not isinstance(features, list) or not features:
        raise HTTPException(status_code=400, detail={"error": "INVALID_STOP_ADDRESS", "lat": lat, "lon": lon})

    place_name = (features[0] or {}).get("place_name")
    if not isinstance(place_name, str) or not place_name.strip():
        raise HTTPException(status_code=400, detail={"error": "INVALID_STOP_ADDRESS", "lat": lat, "lon": lon})


def _validate_velocity(stops: List[ManifestStop]) -> None:
    for prev, cur in zip(stops, stops[1:]):
        dist_km = _haversine_km(prev.lat, prev.lon, cur.lat, cur.lon)
        dt_s = (int(cur.timestamp_ms) - int(prev.timestamp_ms)) / 1000.0
        if dt_s <= 0:
            raise HTTPException(
                status_code=400,
                detail={"error": "INVALID_STOP_TIMESTAMPS", "message": "Non-increasing stop timestamps"},
            )

        speed_kmh = dist_km / (dt_s / 3600.0)
        if speed_kmh < 10.0 or speed_kmh > 120.0:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "INVALID_MANIFEST_VELOCITY",
                    "distance_km": dist_km,
                    "duration_s": dt_s,
                    "speed_kmh": speed_kmh,
                },
            )


@router.post("/daily")
async def submit_daily_manifest(payload: DailyManifestIn) -> Dict[str, Any]:
    if payload.valid_until <= payload.valid_from:
        raise HTTPException(status_code=400, detail={"error": "INVALID_VALID_WINDOW"})

    stops_hash = _stops_hash(payload.stops)

    _validate_velocity(payload.stops)

    for s in payload.stops:
        await _validate_stop_address(float(s.lat), float(s.lon))

    session = await manager.get_db_session()
    async with session:
        existing = await session.execute(
            text(
                """
                SELECT id
                FROM daily_route_manifest
                WHERE driver_id = :driver_id
                  AND stops_hash = :stops_hash
                  AND is_active = TRUE
                LIMIT 1
                """
            ),
            {"driver_id": payload.driver_id, "stops_hash": stops_hash},
        )
        existing_id = existing.scalar_one_or_none()
        if existing_id is not None:
            raise HTTPException(status_code=409, detail={"error": "DUPLICATE_MANIFEST", "manifest_id": int(existing_id)})

        await session.execute(
            text(
                """
                UPDATE daily_route_manifest
                SET is_active = FALSE
                WHERE driver_id = :driver_id AND is_active = TRUE
                """
            ),
            {"driver_id": payload.driver_id},
        )

        inserted = await session.execute(
            text(
                """
                INSERT INTO daily_route_manifest (driver_id, valid_from, valid_until, stops_hash, stops, is_active)
                VALUES (:driver_id, :valid_from, :valid_until, :stops_hash, :stops::jsonb, TRUE)
                RETURNING id
                """
            ),
            {
                "driver_id": payload.driver_id,
                "valid_from": payload.valid_from,
                "valid_until": payload.valid_until,
                "stops_hash": stops_hash,
                "stops": json.dumps([s.model_dump() for s in payload.stops]),
            },
        )
        manifest_id = inserted.scalar_one()
        await session.commit()

    return {"status": "accepted", "manifest_id": int(manifest_id), "stops_hash": stops_hash}

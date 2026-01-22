from __future__ import annotations

import json
from typing import Any, Dict, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class VehicleService:
    async def get_vehicle_by_id(self, db: AsyncSession, vehicle_id: int) -> Optional[Dict[str, Any]]:
        result = await db.execute(
            text(
                """
                SELECT
                    id,
                    driver_id,
                    plate_number,
                    vehicle_type,
                    manufacture_year,
                    seating_capacity,
                    luggage_capacity,
                    current_odometer,
                    cleanliness_score,
                    rc_owner_name,
                    rc_payload,
                    dl_holder_name,
                    dl_payload,
                    verified_at,
                    edit_locked,
                    source,
                    created_at,
                    updated_at
                FROM vehicles
                WHERE id = :vehicle_id
                LIMIT 1
                """
            ),
            {"vehicle_id": int(vehicle_id)},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def get_vehicle_by_plate_number(self, db: AsyncSession, plate_number: str) -> Optional[Dict[str, Any]]:
        plate = (plate_number or "").strip().upper()
        if not plate:
            return None

        result = await db.execute(
            text(
                """
                SELECT
                    id,
                    driver_id,
                    plate_number,
                    vehicle_type,
                    manufacture_year,
                    seating_capacity,
                    luggage_capacity,
                    current_odometer,
                    cleanliness_score,
                    rc_owner_name,
                    rc_payload,
                    dl_holder_name,
                    dl_payload,
                    verified_at,
                    edit_locked,
                    source,
                    created_at,
                    updated_at
                FROM vehicles
                WHERE plate_number = :plate_number
                LIMIT 1
                """
            ),
            {"plate_number": plate},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def create_locked_vehicle(self, db: AsyncSession, data: Dict[str, Any]) -> Dict[str, Any]:
        driver_id = str(data.get("driver_id") or "").strip()
        plate_number = str(data.get("plate_number") or "").strip().upper()
        if not driver_id:
            raise ValueError("driver_id is required")
        if not plate_number:
            raise ValueError("plate_number is required")

        existing = await self.get_vehicle_by_plate_number(db, plate_number)
        if existing is not None:
            existing_driver_id = str(existing.get("driver_id") or "").strip()
            if existing_driver_id and existing_driver_id != driver_id:
                raise ValueError("plate_number already linked to another driver")

            if bool(existing.get("edit_locked")) or str(existing.get("source") or "").upper() == "DIGILOCKER_VERIFIED":
                print(f"🔒 VEHICLE LOCKED: {plate_number} linked to {driver_id}")
                return existing

            await db.execute(
                text(
                    """
                    UPDATE vehicles
                    SET
                        vehicle_type = COALESCE(:vehicle_type, vehicle_type),
                        manufacture_year = COALESCE(:manufacture_year, manufacture_year),
                        seating_capacity = COALESCE(:seating_capacity, seating_capacity),
                        luggage_capacity = COALESCE(:luggage_capacity, luggage_capacity),
                        rc_owner_name = COALESCE(:rc_owner_name, rc_owner_name),
                        rc_payload = COALESCE(:rc_payload::jsonb, rc_payload),
                        dl_holder_name = COALESCE(:dl_holder_name, dl_holder_name),
                        dl_payload = COALESCE(:dl_payload::jsonb, dl_payload),
                        verified_at = CURRENT_TIMESTAMP,
                        edit_locked = TRUE,
                        source = 'DIGILOCKER_VERIFIED'
                    WHERE id = :vehicle_id
                    """
                ),
                {
                    "vehicle_id": int(existing["id"]),
                    "vehicle_type": (str(data.get("vehicle_type") or "").strip() or None),
                    "manufacture_year": _safe_int(data.get("manufacture_year")),
                    "seating_capacity": _safe_int(data.get("seating_capacity")),
                    "luggage_capacity": _safe_int(data.get("luggage_capacity")),
                    "rc_owner_name": _safe_str(data.get("rc_owner_name")),
                    "rc_payload": _safe_json(data.get("rc_payload")),
                    "dl_holder_name": _safe_str(data.get("dl_holder_name")),
                    "dl_payload": _safe_json(data.get("dl_payload")),
                },
            )
            await db.commit()

            updated = await self.get_vehicle_by_id(db, int(existing["id"]))
            print(f"🔒 VEHICLE LOCKED: {plate_number} linked to {driver_id}")
            return updated if updated is not None else existing

        result = await db.execute(
            text(
                """
                INSERT INTO vehicles (
                    driver_id,
                    plate_number,
                    vehicle_type,
                    manufacture_year,
                    seating_capacity,
                    luggage_capacity,
                    current_odometer,
                    cleanliness_score,
                    rc_owner_name,
                    rc_payload,
                    dl_holder_name,
                    dl_payload,
                    verified_at,
                    edit_locked,
                    source
                )
                VALUES (
                    :driver_id,
                    :plate_number,
                    COALESCE(:vehicle_type, 'auto'),
                    :manufacture_year,
                    :seating_capacity,
                    :luggage_capacity,
                    :current_odometer,
                    :cleanliness_score,
                    :rc_owner_name,
                    :rc_payload::jsonb,
                    :dl_holder_name,
                    :dl_payload::jsonb,
                    CURRENT_TIMESTAMP,
                    TRUE,
                    'DIGILOCKER_VERIFIED'
                )
                RETURNING
                    id,
                    driver_id,
                    plate_number,
                    vehicle_type,
                    manufacture_year,
                    seating_capacity,
                    luggage_capacity,
                    current_odometer,
                    cleanliness_score,
                    rc_owner_name,
                    rc_payload,
                    dl_holder_name,
                    dl_payload,
                    verified_at,
                    edit_locked,
                    source,
                    created_at,
                    updated_at
                """
            ),
            {
                "driver_id": driver_id,
                "plate_number": plate_number,
                "vehicle_type": (str(data.get("vehicle_type") or "").strip() or None),
                "manufacture_year": _safe_int(data.get("manufacture_year")),
                "seating_capacity": _safe_int(data.get("seating_capacity")),
                "luggage_capacity": _safe_int(data.get("luggage_capacity")),
                "current_odometer": _safe_float(data.get("current_odometer")),
                "cleanliness_score": _safe_float(data.get("cleanliness_score")),
                "rc_owner_name": _safe_str(data.get("rc_owner_name")),
                "rc_payload": _safe_json(data.get("rc_payload")),
                "dl_holder_name": _safe_str(data.get("dl_holder_name")),
                "dl_payload": _safe_json(data.get("dl_payload")),
            },
        )
        await db.commit()

        row = result.mappings().first()
        if not row:
            raise RuntimeError("failed to create vehicle")

        created = dict(row)
        print(f"🔒 VEHICLE LOCKED: {plate_number} linked to {driver_id}")
        return created

    async def update_vehicle(self, db: AsyncSession, vehicle_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
        vehicle = await self.get_vehicle_by_id(db, int(vehicle_id))
        if vehicle is None:
            raise ValueError("vehicle not found")

        source = str(vehicle.get("source") or "").upper()
        is_locked = bool(vehicle.get("edit_locked")) or source == "DIGILOCKER_VERIFIED"

        allowed_keys = {
            "driver_id",
            "plate_number",
            "vehicle_type",
            "manufacture_year",
            "seating_capacity",
            "luggage_capacity",
            "current_odometer",
            "cleanliness_score",
            "rc_owner_name",
            "rc_payload",
            "dl_holder_name",
            "dl_payload",
            "verified_at",
            "edit_locked",
            "source",
        }

        sanitized: Dict[str, Any] = {k: updates.get(k) for k in updates.keys() if k in allowed_keys}

        if is_locked:
            disallowed = sorted({k for k in sanitized.keys() if k not in {"current_odometer", "cleanliness_score"}})
            if disallowed:
                raise PermissionError("vehicle is locked")

        set_clauses = []
        params: Dict[str, Any] = {"vehicle_id": int(vehicle_id)}

        if "driver_id" in sanitized:
            set_clauses.append("driver_id = :driver_id")
            params["driver_id"] = str(sanitized.get("driver_id") or "").strip()
        if "plate_number" in sanitized:
            set_clauses.append("plate_number = :plate_number")
            params["plate_number"] = str(sanitized.get("plate_number") or "").strip().upper()
        if "vehicle_type" in sanitized:
            set_clauses.append("vehicle_type = :vehicle_type")
            params["vehicle_type"] = _safe_str(sanitized.get("vehicle_type"))
        if "manufacture_year" in sanitized:
            set_clauses.append("manufacture_year = :manufacture_year")
            params["manufacture_year"] = _safe_int(sanitized.get("manufacture_year"))
        if "seating_capacity" in sanitized:
            set_clauses.append("seating_capacity = :seating_capacity")
            params["seating_capacity"] = _safe_int(sanitized.get("seating_capacity"))
        if "luggage_capacity" in sanitized:
            set_clauses.append("luggage_capacity = :luggage_capacity")
            params["luggage_capacity"] = _safe_int(sanitized.get("luggage_capacity"))
        if "current_odometer" in sanitized:
            set_clauses.append("current_odometer = :current_odometer")
            params["current_odometer"] = _safe_float(sanitized.get("current_odometer"))
        if "cleanliness_score" in sanitized:
            set_clauses.append("cleanliness_score = :cleanliness_score")
            params["cleanliness_score"] = _safe_float(sanitized.get("cleanliness_score"))
        if "rc_owner_name" in sanitized:
            set_clauses.append("rc_owner_name = :rc_owner_name")
            params["rc_owner_name"] = _safe_str(sanitized.get("rc_owner_name"))
        if "rc_payload" in sanitized:
            set_clauses.append("rc_payload = :rc_payload::jsonb")
            params["rc_payload"] = _safe_json(sanitized.get("rc_payload"))
        if "dl_holder_name" in sanitized:
            set_clauses.append("dl_holder_name = :dl_holder_name")
            params["dl_holder_name"] = _safe_str(sanitized.get("dl_holder_name"))
        if "dl_payload" in sanitized:
            set_clauses.append("dl_payload = :dl_payload::jsonb")
            params["dl_payload"] = _safe_json(sanitized.get("dl_payload"))
        if "verified_at" in sanitized:
            set_clauses.append("verified_at = :verified_at")
            params["verified_at"] = sanitized.get("verified_at")
        if "edit_locked" in sanitized:
            set_clauses.append("edit_locked = :edit_locked")
            params["edit_locked"] = bool(sanitized.get("edit_locked"))
        if "source" in sanitized:
            set_clauses.append("source = :source")
            params["source"] = _safe_str(sanitized.get("source"))

        if not set_clauses:
            return vehicle

        await db.execute(
            text(
                f"""
                UPDATE vehicles
                SET {', '.join(set_clauses)}
                WHERE id = :vehicle_id
                """
            ),
            params,
        )
        await db.commit()

        updated = await self.get_vehicle_by_id(db, int(vehicle_id))
        if updated is None:
            raise RuntimeError("vehicle update failed")
        return updated


def _safe_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(float(value))
    except Exception:
        return None


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _safe_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    s = str(value).strip()
    return s if s else None


def _safe_json(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        return raw
    if isinstance(value, (dict, list)):
        return json.dumps(value, default=str)
    return json.dumps(value, default=str)

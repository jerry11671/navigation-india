from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.brain.vehicle_service import VehicleService
from app.sentinel.digilocker_client import DigiLockerClient


class IroncladBureaucrat:
    def __init__(
        self,
        *,
        digilocker: Optional[DigiLockerClient] = None,
        vehicle_service: Optional[VehicleService] = None,
    ) -> None:
        self._digilocker = digilocker or DigiLockerClient()
        self._vehicles = vehicle_service or VehicleService()

    async def fetch_and_lock(
        self,
        *,
        db: AsyncSession,
        driver_id: str,
        auth_code: str,
    ) -> Dict[str, Any]:
        driver_id = str(driver_id or "").strip()
        if not driver_id:
            return {"status": "FAILED", "error": "DRIVER_ID_REQUIRED"}

        docs = await self._digilocker.fetch_documents(auth_code)
        if str(docs.get("status") or "").upper() != "SUCCESS":
            out = dict(docs)
            out.setdefault("status", "FAILED")
            return out

        documents = docs.get("documents")
        if not isinstance(documents, dict):
            return {"status": "FAILED", "error": "MISSING_DOCS"}

        dl = documents.get("dl")
        rc = documents.get("rc")
        if not isinstance(dl, dict) or not isinstance(rc, dict):
            return {"status": "FAILED", "error": "MISSING_DOCS"}

        if not self._is_dl_valid(dl):
            return {"status": "REJECTED", "error": "DL_INVALID"}

        dl_holder_name = self._extract_dl_holder_name(dl)
        rc_owner_name = self._extract_rc_owner_name(rc)
        plate_number = self._extract_plate_number(rc)
        vehicle_type = self._extract_vehicle_type(rc)
        manufacture_year = self._extract_manufacture_year(rc)

        if not plate_number:
            return {"status": "FAILED", "error": "PLATE_NUMBER_MISSING"}

        vehicle = await self._vehicles.create_locked_vehicle(
            db,
            {
                "driver_id": driver_id,
                "plate_number": plate_number,
                "vehicle_type": vehicle_type,
                "manufacture_year": manufacture_year,
                "rc_owner_name": rc_owner_name,
                "rc_payload": rc,
                "dl_holder_name": dl_holder_name,
                "dl_payload": dl,
            },
        )

        ownership_match = self._fuzzy_match(dl_holder_name, rc_owner_name)
        if not ownership_match:
            return {
                "status": "PENDING_CONSENT",
                "error": "OWNERSHIP_MISMATCH",
                "driver_id": driver_id,
                "vehicle": vehicle,
                "dl_holder_name": dl_holder_name,
                "rc_owner_name": rc_owner_name,
            }

        return {
            "status": "SUCCESS",
            "driver_id": driver_id,
            "vehicle": vehicle,
            "dl_holder_name": dl_holder_name,
            "rc_owner_name": rc_owner_name,
        }

    def _is_dl_valid(self, dl: Dict[str, Any]) -> bool:
        validity = dl.get("validity")
        if not isinstance(validity, dict):
            return False

        raw = validity.get("non_transport")
        parsed = _parse_date(raw)
        if parsed is None:
            return False

        return parsed >= date.today()

    def _fuzzy_match(self, left: Optional[str], right: Optional[str]) -> bool:
        a = _normalize_name(left)
        b = _normalize_name(right)
        if not a or not b:
            return False
        return a == b

    def _extract_dl_holder_name(self, dl: Dict[str, Any]) -> Optional[str]:
        return _find_first_str(dl, {"name", "holder_name", "full_name", "license_holder_name"})

    def _extract_rc_owner_name(self, rc: Dict[str, Any]) -> Optional[str]:
        return _find_first_str(rc, {"owner_name", "owner", "registered_owner", "name"})

    def _extract_plate_number(self, rc: Dict[str, Any]) -> Optional[str]:
        plate = _find_first_str(
            rc,
            {
                "plate_number",
                "registration_number",
                "vehicle_registration_number",
                "vehicle_reg_no",
                "reg_no",
                "rc_number",
            },
        )
        if not plate:
            return None
        plate = plate.strip().upper()
        plate = re.sub(r"\s+", "", plate)
        return plate or None

    def _extract_vehicle_type(self, rc: Dict[str, Any]) -> str:
        value = _find_first_str(rc, {"vehicle_type", "category", "class", "vehicle_class"})
        value = (value or "").strip().lower()
        return value or "auto"

    def _extract_manufacture_year(self, rc: Dict[str, Any]) -> Optional[int]:
        raw = _find_first_str(rc, {"manufacture_year", "mfg_year", "year_of_manufacture", "year"})
        if not raw:
            return None
        try:
            year = int(float(str(raw).strip()))
        except Exception:
            return None
        if year < 1900 or year > (date.today().year + 1):
            return None
        return year


def _normalize_name(value: Optional[str]) -> str:
    s = str(value or "").strip().lower()
    if not s:
        return ""
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _find_first_str(obj: Any, keys: set[str]) -> Optional[str]:
    value, _ = _find_first(obj, keys)
    if value is None:
        return None
    return str(value).strip() or None


def _find_first(obj: Any, keys: set[str]) -> Tuple[Optional[Any], bool]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            k_s = str(k or "").strip().lower()
            if k_s in keys:
                if isinstance(v, str) and v.strip():
                    return v.strip(), True
                if v is not None and not isinstance(v, (dict, list)):
                    return v, True

        for v in obj.values():
            found, ok = _find_first(v, keys)
            if ok:
                return found, True
        return None, False

    if isinstance(obj, list):
        for item in obj:
            found, ok = _find_first(item, keys)
            if ok:
                return found, True
        return None, False

    return None, False


def _parse_date(value: Any) -> Optional[date]:
    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    raw = str(value).strip()
    if not raw:
        return None

    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except Exception:
            pass

    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
    except Exception:
        return None

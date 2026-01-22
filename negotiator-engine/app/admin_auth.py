from __future__ import annotations

import json
import os
import time
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
import jwt

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from fastapi_limiter.depends import RateLimiter
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.core.connections import ConnectionManager
from app.core.config import settings
from app.core.auth import UserPayload, require_admin
from app.core.rate_limit import rate_limit_callback
from app.core.security import safe_user_dict, verify_password
from app.crud.user import get_user_by_email
from app.sentinel.bureaucrat import IroncladBureaucrat


router = APIRouter(prefix="/api/v1", tags=["admin-auth"])
manager = ConnectionManager()
_bureaucrat = IroncladBureaucrat()


class AdminLoginIn(BaseModel):
    identifier: str = Field(min_length=1)
    password: str = Field(min_length=1)


class BureaucratOnboardIn(BaseModel):
    driver_id: str = Field(min_length=1)
    auth_code: str = Field(min_length=1)


async def _fetch_user_entitlement(user_id: str) -> str:
    base_url = (
        os.getenv("SUBSCRIPTION_AGENT_URL")
        or os.getenv("SUBSCRIPTION_URL")
        or os.getenv("SUBSCRIPTION_SERVICE_URL")
    )
    base_url = str(base_url or "").strip()
    if not base_url:
        return "BASIC"

    url = f"{base_url.rstrip('/')}/entitlements/{user_id}"
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(url)
    except Exception:
        return "BASIC"

    if resp.status_code != 200:
        return "BASIC"

    try:
        data = resp.json()
    except Exception:
        return "BASIC"

    if not isinstance(data, dict):
        return "BASIC"

    tier = data.get("tier") or data.get("entitlement")
    if not isinstance(tier, str):
        return "BASIC"
    tier = tier.strip().upper()
    return tier if tier else "BASIC"


@router.post(
    "/admin/login/",
    dependencies=[Depends(RateLimiter(times=5, minutes=1, callback=rate_limit_callback))],
)
async def admin_login(body: AdminLoginIn) -> Dict[str, Any]:
    email = (body.identifier or "").strip().lower()
    password = body.password or ""

    session = await manager.get_db_session()
    async with session:
        user = await get_user_by_email(session, email)

    if not user:
        return JSONResponse(
            status_code=401,
            content={"status": "error", "message": "Invalid credentials"},
        )

    if not bool(user.get("is_active", True)):
        return JSONResponse(
            status_code=401,
            content={"status": "error", "message": "User is inactive"},
        )

    stored_hash = str(user.get("password") or "")
    if not verify_password(stored_hash, password):
        return JSONResponse(
            status_code=401,
            content={"status": "error", "message": "Invalid credentials"},
        )

    role = str(user.get("role") or "").upper()
    if role not in {"ADMIN", "SUPER_ADMIN"}:
        return JSONResponse(
            status_code=403,
            content={"status": "error", "message": "Not authorized"},
        )

    now = int(time.time())
    entitlement = await _fetch_user_entitlement(str(user.get("id")))
    token = jwt.encode(
        {
            "sub": str(user.get("id")),
            "email": email,
            "role": role,
            "entitlement": entitlement,
            "iat": now,
            "exp": now + 3600,
        },
        settings.MAPS_JWT_SECRET,
        algorithm=settings.MAPS_JWT_ALGORITHM,
    )

    return {
        "status": "success",
        "message": "Login successful",
        "data": {
            "token": token,
            "user": safe_user_dict(user),
        },
    }


@router.post("/bureaucrat/onboard/", dependencies=[Depends(require_admin)])
async def bureaucrat_onboard(body: BureaucratOnboardIn, _: UserPayload = Depends(require_admin)) -> Dict[str, Any]:
    session = await manager.get_db_session()
    async with session:
        result = await _bureaucrat.fetch_and_lock(db=session, driver_id=body.driver_id, auth_code=body.auth_code)

        status_raw = str(result.get("status") or "").upper()
        if status_raw == "PENDING_CONSENT":
            vehicle = result.get("vehicle")
            vehicle_id = None
            if isinstance(vehicle, dict):
                vehicle_id = vehicle.get("id")

            payload = {
                "driver_id": result.get("driver_id"),
                "vehicle": vehicle,
                "dl_holder_name": result.get("dl_holder_name"),
                "rc_owner_name": result.get("rc_owner_name"),
            }

            existing = await session.execute(
                text(
                    """
                    SELECT id
                    FROM bureaucrat_alerts
                    WHERE alert_type = 'OWNERSHIP_MISMATCH'
                      AND driver_id = :driver_id
                      AND (vehicle_id = :vehicle_id OR (:vehicle_id IS NULL AND vehicle_id IS NULL))
                      AND resolved_at IS NULL
                    LIMIT 1
                    """
                ),
                {
                    "driver_id": str(body.driver_id),
                    "vehicle_id": vehicle_id,
                },
            )
            existing_id = existing.scalar_one_or_none()
            if existing_id is None:
                await session.execute(
                    text(
                        """
                        INSERT INTO bureaucrat_alerts (alert_type, driver_id, vehicle_id, payload)
                        VALUES ('OWNERSHIP_MISMATCH', :driver_id, :vehicle_id, :payload::jsonb)
                        """
                    ),
                    {
                        "driver_id": str(body.driver_id),
                        "vehicle_id": vehicle_id,
                        "payload": json.dumps(payload, default=str),
                    },
                )
                await session.commit()

        return result


@router.get("/bureaucrat/metrics/verification-purity", dependencies=[Depends(require_admin)])
async def bureaucrat_verification_purity(_: UserPayload = Depends(require_admin)) -> Dict[str, Any]:
    session = await manager.get_db_session()
    async with session:
        result = await session.execute(
            text(
                """
                SELECT
                    COUNT(*) FILTER (WHERE upper(source) = 'DIGILOCKER_VERIFIED') AS verified,
                    COUNT(*) FILTER (WHERE upper(source) IS DISTINCT FROM 'DIGILOCKER_VERIFIED') AS manual,
                    COUNT(*) AS total
                FROM vehicles
                """
            )
        )
        row = result.mappings().first() or {}

    verified = int(row.get("verified") or 0)
    manual = int(row.get("manual") or 0)
    total = int(row.get("total") or 0)
    purity_percent = float((verified / total) * 100.0) if total > 0 else 0.0

    return {
        "verified": verified,
        "manual": manual,
        "total": total,
        "purity_percent": round(purity_percent, 4),
    }


@router.get("/bureaucrat/alerts/ownership-mismatch", dependencies=[Depends(require_admin)])
async def bureaucrat_ownership_mismatch_alerts(
    limit: int = Query(default=50, ge=1, le=500),
    include_resolved: bool = Query(default=False),
    _: UserPayload = Depends(require_admin),
) -> Dict[str, Any]:
    session = await manager.get_db_session()
    async with session:
        if include_resolved:
            stmt = text(
                """
                SELECT id, alert_type, driver_id, vehicle_id, payload, created_at, resolved_at
                FROM bureaucrat_alerts
                WHERE alert_type = 'OWNERSHIP_MISMATCH'
                ORDER BY created_at DESC
                LIMIT :limit
                """
            )
            params = {"limit": int(limit)}
        else:
            stmt = text(
                """
                SELECT id, alert_type, driver_id, vehicle_id, payload, created_at, resolved_at
                FROM bureaucrat_alerts
                WHERE alert_type = 'OWNERSHIP_MISMATCH'
                  AND resolved_at IS NULL
                ORDER BY created_at DESC
                LIMIT :limit
                """
            )
            params = {"limit": int(limit)}

        result = await session.execute(stmt, params)
        alerts = [dict(r) for r in (result.mappings().all() or [])]

        unresolved_count = 0
        if not include_resolved:
            unresolved_count = len(alerts)
        else:
            count_res = await session.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM bureaucrat_alerts
                    WHERE alert_type = 'OWNERSHIP_MISMATCH'
                      AND resolved_at IS NULL
                    """
                )
            )
            unresolved_count = int(count_res.scalar_one() or 0)

    return {
        "unresolved_count": int(unresolved_count),
        "alerts": alerts,
    }


@router.post("/bureaucrat/alerts/{alert_id}/resolve", dependencies=[Depends(require_admin)])
async def bureaucrat_resolve_alert(alert_id: int, _: UserPayload = Depends(require_admin)) -> Dict[str, Any]:
    session = await manager.get_db_session()
    async with session:
        updated = await session.execute(
            text(
                """
                UPDATE bureaucrat_alerts
                SET resolved_at = CURRENT_TIMESTAMP
                WHERE id = :alert_id
                  AND resolved_at IS NULL
                RETURNING id
                """
            ),
            {"alert_id": int(alert_id)},
        )
        row = updated.first()
        await session.commit()

    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "ALERT_NOT_FOUND"})

    return {"status": "resolved", "alert_id": int(alert_id)}


@router.get("/bureaucrat/reports/registrations", dependencies=[Depends(require_admin)])
async def bureaucrat_registrations_report(
    days: int = Query(default=14, ge=1, le=365),
    limit: int = Query(default=200, ge=1, le=5000),
    _: UserPayload = Depends(require_admin),
) -> Dict[str, Any]:
    since = datetime.utcnow() - timedelta(days=int(days))

    session = await manager.get_db_session()
    async with session:
        result = await session.execute(
            text(
                """
                SELECT
                    id,
                    driver_id,
                    plate_number,
                    vehicle_type,
                    manufacture_year,
                    rc_owner_name,
                    dl_holder_name,
                    rc_payload,
                    dl_payload,
                    verified_at,
                    source,
                    created_at
                FROM vehicles
                WHERE created_at >= :since
                ORDER BY created_at DESC
                LIMIT :limit
                """
            ),
            {"since": since, "limit": int(limit)},
        )
        rows = [dict(r) for r in (result.mappings().all() or [])]

    today = date.today()
    items: List[Dict[str, Any]] = []
    by_state: Dict[str, int] = {}
    by_vehicle_type: Dict[str, int] = {}
    driver_ages: List[float] = []
    vehicle_ages_months: List[int] = []

    for row in rows:
        rc_payload = row.get("rc_payload") if isinstance(row.get("rc_payload"), dict) else {}
        dl_payload = row.get("dl_payload") if isinstance(row.get("dl_payload"), dict) else {}

        dob = _find_first_str(dl_payload, {"dob", "date_of_birth", "birth_date"})
        driver_age_years = _age_years(dob)
        if driver_age_years is not None:
            driver_ages.append(driver_age_years)

        manufacture_year = row.get("manufacture_year")
        vehicle_age_months = _vehicle_age_months(manufacture_year, today)
        if vehicle_age_months is not None:
            vehicle_ages_months.append(vehicle_age_months)

        state = (
            _find_first_str(rc_payload, {"state", "state_name"})
            or _find_first_str(dl_payload, {"state", "state_name"})
            or "UNKNOWN"
        )
        state = str(state).strip().upper() if state else "UNKNOWN"
        by_state[state] = int(by_state.get(state, 0) + 1)

        vtype = str(row.get("vehicle_type") or "").strip().lower() or "auto"
        by_vehicle_type[vtype] = int(by_vehicle_type.get(vtype, 0) + 1)

        items.append(
            {
                "vehicle_id": row.get("id"),
                "driver_id": row.get("driver_id"),
                "plate_number": row.get("plate_number"),
                "vehicle_type": vtype,
                "manufacture_year": manufacture_year,
                "vehicle_age_months": vehicle_age_months,
                "driver_age_years": driver_age_years,
                "state": state,
                "dl_holder_name": row.get("dl_holder_name"),
                "rc_owner_name": row.get("rc_owner_name"),
                "source": row.get("source"),
                "verified_at": row.get("verified_at"),
                "created_at": row.get("created_at"),
            }
        )

    driver_age_stats = _stats(driver_ages)
    vehicle_age_stats = _stats(vehicle_ages_months)

    return {
        "since": since.isoformat(),
        "count": len(items),
        "by_state": by_state,
        "by_vehicle_type": by_vehicle_type,
        "driver_age_years": driver_age_stats,
        "vehicle_age_months": vehicle_age_stats,
        "items": items,
    }


def _find_first_str(obj: Any, keys: set[str]) -> Optional[str]:
    value, ok = _find_first(obj, {k.strip().lower() for k in keys if k and k.strip()})
    if not ok or value is None:
        return None
    s = str(value).strip()
    return s if s else None


def _find_first(obj: Any, keys: set[str]) -> tuple[Optional[Any], bool]:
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


def _age_years(dob: Any) -> Optional[float]:
    d = _parse_date(dob)
    if d is None:
        return None
    today = date.today()
    if d > today:
        return None

    years = today.year - d.year
    if (today.month, today.day) < (d.month, d.day):
        years -= 1
    return float(max(0, years))


def _vehicle_age_months(manufacture_year: Any, today: date) -> Optional[int]:
    if manufacture_year is None:
        return None
    try:
        year = int(float(manufacture_year))
    except Exception:
        return None

    if year < 1900 or year > (today.year + 1):
        return None
    return int(max(0, (today.year - year) * 12))


def _stats(values: List[Any]) -> Dict[str, Any]:
    cleaned: List[float] = []
    for v in values or []:
        try:
            cleaned.append(float(v))
        except Exception:
            continue
    if not cleaned:
        return {"count": 0, "avg": None, "min": None, "max": None}

    return {
        "count": len(cleaned),
        "avg": round(sum(cleaned) / len(cleaned), 4),
        "min": min(cleaned),
        "max": max(cleaned),
    }

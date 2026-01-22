from __future__ import annotations

import os
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from shared.rbac import AdminRole, extract_role_from_jwt
from shared.resource_provider import get_resource_provider

router = APIRouter(tags=["growth"])


class AdminContext(BaseModel):
    admin_id: str
    role: str


def _allow_dev_auth_bypass() -> bool:
    return (os.getenv("ALLOW_DEV_AUTH_BYPASS") or "").strip().lower() in {"1", "true", "yes", "y"}


def get_current_admin_or_dev(authorization: Optional[str] = Header(None, alias="Authorization")) -> AdminContext:
    if _allow_dev_auth_bypass():
        return AdminContext(admin_id="dev-admin", role=AdminRole.ADMIN_3.value)

    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header")

    role = extract_role_from_jwt(token)
    if role is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid admin role")

    admin_id = "unknown-admin"
    try:
        import jwt

        secret = os.getenv("NAVIGATE_JWT_SECRET") or os.getenv("JWT_SECRET") or "default_jwt_secret_change_in_production"
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
        admin_id = str(decoded.get("admin_id") or decoded.get("id") or decoded.get("sub") or admin_id)
    except Exception:
        pass

    return AdminContext(admin_id=admin_id, role=role.value)


def require_admin3(admin: AdminContext = Depends(get_current_admin_or_dev)) -> AdminContext:
    if admin.role != AdminRole.ADMIN_3.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    return admin


class BudgetUpdateIn(BaseModel):
    total_limit: float = Field(..., gt=0)


@router.post("/config/budget")
def update_budget(payload: BudgetUpdateIn, admin: AdminContext = Depends(require_admin3)) -> dict:
    provider = get_resource_provider()
    service_name = os.getenv("SERVICE_NAME", "treasurer")

    with provider.get_postgres_connection(service_name) as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE growth_budget SET total_limit = %s WHERE campaign_name = %s",
                    (Decimal(str(payload.total_limit)), "GLOBAL_REFERRAL_2026"),
                )
                updated = int(cur.rowcount or 0)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    if updated == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="campaign_not_found")

    return {"status": "UPDATED", "campaign": "GLOBAL_REFERRAL_2026", "new_limit": payload.total_limit}

from typing import Any, Dict, Optional

import jwt
from fastapi import Header, HTTPException, status
from pydantic import BaseModel

from app.core.config import settings


class AdminContext(BaseModel):
    admin_id: str
    role: Optional[str] = None
    claims: Dict[str, Any]


class UserContext(BaseModel):
    user_id: str
    entitlement: Optional[str] = None
    claims: Dict[str, Any]


def _extract_role(claims: Dict[str, Any]) -> Optional[str]:
    role_value = claims.get("role") or claims.get("roles")
    if isinstance(role_value, list):
        role_value = role_value[0] if role_value else None
    if role_value is None:
        return None
    role_str = str(role_value).strip()
    if not role_str:
        return None
    return role_str.lower().replace("_", "-")


def _extract_entitlement(claims: Dict[str, Any]) -> Optional[str]:
    entitlement_value = (
        claims.get("entitlement")
        or claims.get("tier")
        or claims.get("subscription_tier")
        or claims.get("subscriptionTier")
    )
    if entitlement_value is None:
        return None
    try:
        if isinstance(entitlement_value, str):
            parsed = entitlement_value.strip()
            return parsed if parsed else None
        if isinstance(entitlement_value, dict):
            nested = entitlement_value.get("entitlement") or entitlement_value.get("tier")
            if isinstance(nested, str):
                nested_parsed = nested.strip()
                return nested_parsed if nested_parsed else None
    except Exception:
        return None
    parsed_fallback = str(entitlement_value).strip()
    return parsed_fallback if parsed_fallback else None


async def get_current_admin(authorization: Optional[str] = Header(None, alias="Authorization")) -> AdminContext:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header")

    try:
        claims = jwt.decode(token, settings.NAVIGATE_JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    admin_id = str(claims.get("admin_id") or claims.get("id") or claims.get("sub") or "unknown-admin")
    role = _extract_role(claims)
    return AdminContext(admin_id=admin_id, role=role, claims=claims)


async def get_current_user(authorization: Optional[str] = Header(None, alias="Authorization")) -> UserContext:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header")

    try:
        claims = jwt.decode(token, settings.NAVIGATE_JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user_id = str(
        claims.get("user_id")
        or claims.get("passenger_id")
        or claims.get("driver_id")
        or claims.get("rider_id")
        or claims.get("id")
        or claims.get("sub")
        or "unknown-user"
    )
    entitlement = _extract_entitlement(claims)
    return UserContext(user_id=user_id, entitlement=entitlement, claims=claims)

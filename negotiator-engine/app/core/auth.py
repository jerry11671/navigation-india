from __future__ import annotations

from typing import Any, Dict, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

from app.core.config import settings


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


class UserPayload(BaseModel):
    user_id: str
    entitlement: str = "BASIC"
    role: str = "USER"
    name: Optional[str] = None
    phone: Optional[str] = None


def _extract_entitlement(claims: Dict[str, Any]) -> str:
    raw: Any = claims.get("entitlement")
    if raw is None:
        raw = claims.get("tier")
    if raw is None:
        raw = claims.get("subscription_tier")
    if raw is None:
        raw = claims.get("subscriptionTier")

    if raw is None:
        return "BASIC"

    if isinstance(raw, str):
        tier = raw.strip().upper()
        return tier if tier else "BASIC"

    if isinstance(raw, dict):
        nested = raw.get("entitlement")
        if nested is None:
            nested = raw.get("tier")
        if isinstance(nested, str):
            tier = nested.strip().upper()
            return tier if tier else "BASIC"

    tier = str(raw).strip().upper()
    return tier if tier else "BASIC"


def get_current_user(token: str = Depends(oauth2_scheme)) -> UserPayload:
    raw = (token or "").strip()
    if raw.lower().startswith("bearer "):
        raw = raw[7:].strip()

    try:
        claims = jwt.decode(raw, settings.MAPS_JWT_SECRET, algorithms=[settings.MAPS_JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "TOKEN_EXPIRED"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "INVALID_TOKEN"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not isinstance(claims, dict):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "INVALID_TOKEN"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    sub: Optional[str] = claims.get("sub")
    if sub is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "INVALID_TOKEN"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = str(sub).strip()
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "INVALID_TOKEN"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    role_raw = claims.get("role")
    role = str(role_raw or "").strip().upper() if role_raw is not None else ""
    role = role if role else "USER"

    return UserPayload(user_id=user_id, entitlement=_extract_entitlement(claims), role=role)


def require_admin(user: UserPayload = Depends(get_current_user)) -> UserPayload:
    if user.role not in {"ADMIN", "SUPER_ADMIN"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "NOT_AUTHORIZED"},
        )
    return user

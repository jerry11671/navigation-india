from __future__ import annotations

import os
from typing import Any, Optional

import jwt
from fastapi import Depends, Header, HTTPException, status
from pydantic import BaseModel

from app.core.config import settings


class AuthContext(BaseModel):
    subject: str
    role: Optional[str] = None
    claims: dict[str, Any] = {}


def _jwt_secret() -> str:
    secret = (settings.NAVIGATE_JWT_SECRET or settings.JWT_SECRET).strip() or (os.getenv("NAVIGATE_JWT_SECRET") or os.getenv("JWT_SECRET") or "").strip()
    if not secret:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="JWT secret not configured")
    return secret


def _normalize_role(role: Any) -> str:
    value = str(role or "").strip().upper()
    value = value.replace("-", "_")

    if value.startswith("ADMIN") and len(value) > 5:
        suffix = value[5:]
        if suffix.isdigit():
            value = f"ADMIN_{suffix}"

    return value


def _extract_role(claims: dict[str, Any]) -> Optional[str]:
    raw: Any = claims.get("role")

    if raw is None:
        raw = claims.get("roles")

    if isinstance(raw, list):
        raw = raw[0] if raw else None

    normalized = _normalize_role(raw)
    return normalized or None


def require_authenticated(authorization: Optional[str] = Header(None, alias="Authorization")) -> AuthContext:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header")

    secret = _jwt_secret()

    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    subject = str(claims.get("sub") or claims.get("id") or claims.get("admin_id") or "").strip()
    if not subject:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing subject")

    return AuthContext(subject=subject, role=_extract_role(claims), claims=claims)


_L2_ALLOWED = {"ADMIN", "SUPER_ADMIN", "ADMIN_2", "ADMIN_3", "ADMIN_4"}
_L3_ALLOWED = {"SUPER_ADMIN", "ADMIN_3", "ADMIN_4"}


def require_l2_verifier(ctx: AuthContext = Depends(require_authenticated)) -> AuthContext:
    role = _normalize_role(ctx.role)
    if role not in _L2_ALLOWED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    return ctx


def require_l3_adjudicator(ctx: AuthContext = Depends(require_authenticated)) -> AuthContext:
    role = _normalize_role(ctx.role)
    if role not in _L3_ALLOWED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    return ctx

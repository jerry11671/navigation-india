from __future__ import annotations

import asyncio
import json
import os
import time
from typing import Any, Dict, Optional
from urllib.parse import quote
from urllib.request import urlopen

import jwt

from app.core.config import settings


_DEFAULT_ENTITLEMENT = "BASIC"


def _now_unix() -> int:
    return int(time.time())


def mint_token(claims: Dict[str, Any], *, expires_in_seconds: int = 3600) -> str:
    now = _now_unix()
    payload: Dict[str, Any] = dict(claims or {})

    if payload.get("iat") is None:
        payload["iat"] = now

    if payload.get("exp") is None:
        payload["exp"] = now + int(expires_in_seconds)

    token = jwt.encode(payload, settings.NAVIGATE_JWT_SECRET, algorithm="HS256")
    return str(token)


def _subscription_agent_base_url() -> str:
    base_url = (
        os.getenv("SUBSCRIPTION_AGENT_URL")
        or os.getenv("SUBSCRIPTION_URL")
        or os.getenv("SUBSCRIPTION_SERVICE_URL")
        or ""
    )
    return str(base_url or "").strip()


def _fetch_json(url: str, *, timeout_s: float) -> Optional[Dict[str, Any]]:
    with urlopen(url, timeout=float(timeout_s)) as response:
        status_code = response.getcode()
        if status_code != 200:
            return None

        body = response.read()

    try:
        payload = json.loads(body.decode("utf-8"))
    except Exception:
        return None

    if not isinstance(payload, dict):
        return None

    return payload


async def fetch_user_entitlement(user_id: str, *, timeout_s: float = 2.0) -> str:
    base_url = _subscription_agent_base_url()
    if not base_url:
        return _DEFAULT_ENTITLEMENT

    url = f"{base_url.rstrip('/')}/entitlements/{quote(str(user_id))}"

    try:
        data = await asyncio.to_thread(_fetch_json, url, timeout_s=float(timeout_s))
    except Exception:
        return _DEFAULT_ENTITLEMENT

    if not isinstance(data, dict):
        return _DEFAULT_ENTITLEMENT

    tier = data.get("tier") or data.get("entitlement")
    if not isinstance(tier, str):
        return _DEFAULT_ENTITLEMENT

    parsed = tier.strip().upper()
    return parsed if parsed else _DEFAULT_ENTITLEMENT


async def mint_user_token(
    *,
    user_id: str,
    email: Optional[str] = None,
    role: Optional[str] = None,
    entitlement: Optional[str] = None,
    expires_in_seconds: int = 3600,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    resolved_entitlement = entitlement
    if resolved_entitlement is None:
        resolved_entitlement = await fetch_user_entitlement(user_id)

    payload: Dict[str, Any] = {}
    payload.update(extra_claims or {})

    payload["sub"] = str(user_id)
    payload["user_id"] = str(user_id)

    if email is not None:
        payload["email"] = str(email)

    if role is not None:
        payload["role"] = str(role)

    if resolved_entitlement is not None:
        payload["entitlement"] = str(resolved_entitlement)

    return mint_token(payload, expires_in_seconds=int(expires_in_seconds))

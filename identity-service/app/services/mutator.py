from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.genome import GrantEffect, Role, RoleGrant


@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    reason: str
    matched_role_slug: Optional[str] = None
    matched_effect: Optional[str] = None


def _normalize_role_slug(slug: str) -> str:
    return str(slug or "").strip().upper().replace("-", "_")


def _normalize_permission_slug(slug: str) -> str:
    return str(slug or "").strip()


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _is_expired(expires_at: Optional[datetime]) -> bool:
    if expires_at is None:
        return False
    try:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        return _now_utc() > expires_at
    except Exception:
        return True


def _conditions_match(conditions: Dict[str, Any], context: Dict[str, Any]) -> bool:
    if not conditions:
        return True

    if context is None:
        return False

    for key, expected in conditions.items():
        if key not in context:
            return False
        actual = context.get(key)
        if actual != expected:
            return False
    return True


async def _load_role_chain(session: AsyncSession, role: Role, *, max_depth: int = 20) -> List[Role]:
    chain: List[Role] = [role]
    seen_ids = {role.id}

    current = role
    for _ in range(max_depth):
        if current.parent_id is None:
            break

        parent = await session.get(Role, current.parent_id)
        if parent is None:
            break

        if parent.id in seen_ids:
            raise ValueError("Role hierarchy cycle detected")

        chain.append(parent)
        seen_ids.add(parent.id)
        current = parent
    else:
        raise ValueError("Role hierarchy depth exceeded")

    return chain


async def resolve_access(
    session: AsyncSession,
    *,
    role_slug: str,
    permission_slug: str,
    context: Optional[Dict[str, Any]] = None,
) -> AccessDecision:
    role_slug_norm = _normalize_role_slug(role_slug)
    perm_slug_norm = _normalize_permission_slug(permission_slug)

    if not role_slug_norm:
        return AccessDecision(allowed=False, reason="invalid_role_slug")

    if not perm_slug_norm:
        return AccessDecision(allowed=False, reason="invalid_permission_slug")

    role = (
        await session.execute(select(Role).where(Role.slug == role_slug_norm).limit(1))
    ).scalar_one_or_none()
    if role is None:
        return AccessDecision(allowed=False, reason="role_not_found")

    if _is_expired(role.expires_at):
        return AccessDecision(allowed=False, reason="role_expired")

    chain = await _load_role_chain(session, role)

    chain_ids = [r.id for r in chain]
    grants = (
        await session.execute(
            select(RoleGrant).where(
                RoleGrant.role_id.in_(chain_ids),
                RoleGrant.permission_slug == perm_slug_norm,
            )
        )
    ).scalars().all()

    if not grants:
        return AccessDecision(allowed=False, reason="no_matching_grant")

    by_role_id = {g.role_id: g for g in grants}

    matched_allow: Optional[tuple[Role, RoleGrant]] = None

    for r in chain:
        candidate = by_role_id.get(r.id)
        if candidate is None:
            continue
        if not _conditions_match(candidate.conditions or {}, context or {}):
            continue

        if candidate.effect == GrantEffect.DENY:
            return AccessDecision(
                allowed=False,
                reason="explicit_deny",
                matched_role_slug=r.slug,
                matched_effect=candidate.effect.value,
            )

        if candidate.effect == GrantEffect.ALLOW and matched_allow is None:
            matched_allow = (r, candidate)

    if matched_allow is not None:
        r, candidate = matched_allow
        return AccessDecision(
            allowed=True,
            reason="explicit_allow",
            matched_role_slug=r.slug,
            matched_effect=candidate.effect.value,
        )

    return AccessDecision(allowed=False, reason="no_matching_grant")


def compute_expires_at(ttl_seconds: Optional[int]) -> Optional[datetime]:
    if ttl_seconds is None:
        return None
    ttl_int = int(ttl_seconds)
    if ttl_int <= 0:
        return None
    return _now_utc() + timedelta(seconds=ttl_int)

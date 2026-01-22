import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AdminContext, get_current_admin
from app.core.database import get_db
from app.models.genome import AuditLog, Role, RoleGrant
from app.services.mutator import compute_expires_at, resolve_access

router = APIRouter()


def _is_expired(expires_at: Optional[datetime]) -> bool:
    if expires_at is None:
        return False
    try:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) > expires_at
    except Exception:
        return True


class ForkRoleRequest(BaseModel):
    parent_slug: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    new_slug: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    ttl_seconds: Optional[int] = Field(default=None, ge=1)


class ForkRoleResponse(BaseModel):
    status: str
    role_slug: str
    expires_at: Optional[datetime] = None
    copied_grants: int


@router.post("/fork", response_model=ForkRoleResponse)
async def fork_role(
    payload: ForkRoleRequest,
    admin: AdminContext = Depends(get_current_admin),
    session: AsyncSession = Depends(get_db),
) -> ForkRoleResponse:
    parent_slug = payload.parent_slug.strip().upper().replace("-", "_")
    new_slug = payload.new_slug.strip().upper().replace("-", "_")

    expires_at = compute_expires_at(payload.ttl_seconds)

    try:
        async with session.begin():
            parent_role = (
                await session.execute(select(Role).where(Role.slug == parent_slug).limit(1))
            ).scalar_one_or_none()
            if parent_role is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent role not found")

            if _is_expired(parent_role.expires_at):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Parent role is expired")

            existing = (
                await session.execute(select(Role.id).where(Role.slug == new_slug).limit(1))
            ).scalar_one_or_none()
            if existing is not None:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role already exists")

            child_id = uuid.uuid4()
            child_role = Role(
                id=child_id,
                slug=new_slug,
                name=new_slug,
                parent_id=parent_role.id,
                is_immutable=False,
                path=f"{parent_role.path}.{new_slug}",
                expires_at=expires_at,
            )
            session.add(child_role)

            parent_grants = (
                await session.execute(select(RoleGrant).where(RoleGrant.role_id == parent_role.id))
            ).scalars().all()
            copied_grants = 0
            for grant in parent_grants:
                session.add(
                    RoleGrant(
                        role_id=child_id,
                        permission_slug=grant.permission_slug,
                        effect=grant.effect,
                        conditions=grant.conditions,
                    )
                )
                copied_grants += 1

            session.add(
                AuditLog(
                    actor_id=admin.admin_id,
                    action="fork_role",
                    target_resource=f"role:{new_slug}",
                    changes={
                        "parent_slug": parent_slug,
                        "new_slug": new_slug,
                        "ttl_seconds": payload.ttl_seconds,
                        "expires_at": expires_at.isoformat() if expires_at else None,
                    },
                )
            )

        return ForkRoleResponse(status="ok", role_slug=new_slug, expires_at=expires_at, copied_grants=copied_grants)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Fork failed")


class SimulateAccessRequest(BaseModel):
    role_slug: str = Field(min_length=1, max_length=128)
    permission_slug: str = Field(min_length=1, max_length=256)
    context: dict[str, Any] = Field(default_factory=dict)


class SimulateAccessResponse(BaseModel):
    allowed: bool
    reason: str


@router.post("/simulate", response_model=SimulateAccessResponse)
async def simulate_access(
    payload: SimulateAccessRequest,
    _: AdminContext = Depends(get_current_admin),
    session: AsyncSession = Depends(get_db),
) -> SimulateAccessResponse:
    try:
        decision = await resolve_access(
            session,
            role_slug=payload.role_slug,
            permission_slug=payload.permission_slug,
            context=payload.context,
        )
        return SimulateAccessResponse(allowed=decision.allowed, reason=decision.reason)
    except Exception:
        return SimulateAccessResponse(allowed=False, reason="internal_error")

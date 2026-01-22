import enum
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class GrantEffect(str, enum.Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (
        Index("ix_roles_slug", "slug", unique=True),
        Index("ix_roles_parent_id", "parent_id"),
        Index("ix_roles_path", "path"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(length=128), nullable=False)
    name: Mapped[str] = mapped_column(String(length=128), nullable=False)

    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=True)
    is_immutable: Mapped[bool] = mapped_column(Boolean(), nullable=False, server_default=text("false"), default=False)
    path: Mapped[str] = mapped_column(String(length=1024), nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    parent: Mapped[Optional["Role"]] = relationship("Role", remote_side=[id], back_populates="children")
    children: Mapped[List["Role"]] = relationship("Role", back_populates="parent")


class Permission(Base):
    __tablename__ = "permissions"

    slug: Mapped[str] = mapped_column(String(length=256), primary_key=True)
    description: Mapped[str] = mapped_column(String(length=512), nullable=False)


class RoleGrant(Base):
    __tablename__ = "role_grants"

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )
    permission_slug: Mapped[str] = mapped_column(
        String(length=256),
        ForeignKey("permissions.slug", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    effect: Mapped[GrantEffect] = mapped_column(SAEnum(GrantEffect, name="grant_effect", create_type=False), nullable=False)

    conditions: Mapped[Dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

    role: Mapped[Role] = relationship("Role")
    permission: Mapped[Permission] = relationship("Permission")


class UserBinding(Base):
    __tablename__ = "user_bindings"
    __table_args__ = (Index("ix_user_bindings_role_id", "role_id"),)

    user_id: Mapped[str] = mapped_column(String(length=128), primary_key=True)
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    role: Mapped[Role] = relationship("Role")


class SoDPolicy(Base):
    __tablename__ = "sod_policies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(length=128), nullable=False)
    conflicting_permissions: Mapped[List[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_timestamp", "timestamp"),
        Index("ix_audit_logs_actor_id", "actor_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    actor_id: Mapped[str] = mapped_column(String(length=128), nullable=False)
    action: Mapped[str] = mapped_column(String(length=128), nullable=False)
    target_resource: Mapped[str] = mapped_column(String(length=256), nullable=False)
    changes: Mapped[Dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

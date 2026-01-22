from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AuthType(str, Enum):
    NONE = "none"
    HEADER = "header"
    HMAC = "hmac"
    BASIC = "basic"


class WebhookConfig(Base):
    __tablename__ = "webhook_configs"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=func.gen_random_uuid(),
    )
    service_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        unique=True,
        comment="e.g. msg91, twilio, firebase",
    )
    webhook_path: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
        comment="e.g. /webhooks/msg91/otp-status",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    auth_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="none",
        comment="none, header, hmac, basic",
    )
    auth_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        comment="Auth headers, keys, etc.",
    )
    metadata: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        comment="Additional service-specific config",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    created_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

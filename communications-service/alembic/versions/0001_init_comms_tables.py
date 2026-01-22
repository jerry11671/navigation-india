from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    notification_category = postgresql.ENUM(
        "OTP",
        "RIDE",
        "MARKETING",
        name="notification_category",
    )
    notification_category.create(op.get_bind(), checkfirst=True)

    delivery_status = postgresql.ENUM(
        "QUEUED",
        "SENT",
        "DELIVERED",
        "CLICKED",
        "FAILED",
        name="delivery_status",
    )
    delivery_status.create(op.get_bind(), checkfirst=True)

    campaign_status = postgresql.ENUM(
        "DRAFT",
        "SCHEDULED",
        "PROCESSING",
        "COMPLETED",
        "CANCELLED",
        name="campaign_status",
    )
    campaign_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "user_devices",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("fcm_token", sa.Text(), nullable=False),
        sa.Column("device_type", sa.String(length=32), nullable=False),
        sa.Column("app_version", sa.String(length=32), nullable=False),
        sa.Column("language_pref", sa.String(length=8), nullable=False, server_default=sa.text("'en'")),
        sa.Column("timezone", sa.String(length=64), nullable=False, server_default=sa.text("'UTC'")),
        sa.Column(
            "topics",
            postgresql.ARRAY(sa.String(length=64)),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("fcm_token", name="uq_user_devices_fcm_token"),
    )
    op.create_index("ix_user_devices_user_id", "user_devices", ["user_id"], unique=False)

    op.create_table(
        "notification_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("category", notification_category, nullable=False),
        sa.Column("content_encrypted", sa.LargeBinary(), nullable=False),
        sa.Column("delivery_status", delivery_status, nullable=False, server_default=sa.text("'QUEUED'")),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_notification_logs_user_id", "notification_logs", ["user_id"], unique=False)
    op.create_index("ix_notification_logs_category", "notification_logs", ["category"], unique=False)
    op.create_index("ix_notification_logs_delivery_status", "notification_logs", ["delivery_status"], unique=False)

    op.create_table(
        "templates",
        sa.Column("slug", sa.String(length=128), primary_key=True, nullable=False),
        sa.Column(
            "channels",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "versions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "action_buttons",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    op.create_table(
        "campaigns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "query_filter",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", campaign_status, nullable=False, server_default=sa.text("'DRAFT'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_campaigns_status", "campaigns", ["status"], unique=False)
    op.create_index("ix_campaigns_scheduled_at", "campaigns", ["scheduled_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_campaigns_scheduled_at", table_name="campaigns")
    op.drop_index("ix_campaigns_status", table_name="campaigns")
    op.drop_table("campaigns")

    op.drop_table("templates")

    op.drop_index("ix_notification_logs_delivery_status", table_name="notification_logs")
    op.drop_index("ix_notification_logs_category", table_name="notification_logs")
    op.drop_index("ix_notification_logs_user_id", table_name="notification_logs")
    op.drop_table("notification_logs")

    op.drop_index("ix_user_devices_user_id", table_name="user_devices")
    op.drop_table("user_devices")

    campaign_status = postgresql.ENUM(
        "DRAFT",
        "SCHEDULED",
        "PROCESSING",
        "COMPLETED",
        "CANCELLED",
        name="campaign_status",
    )
    campaign_status.drop(op.get_bind(), checkfirst=True)

    delivery_status = postgresql.ENUM(
        "QUEUED",
        "SENT",
        "DELIVERED",
        "CLICKED",
        "FAILED",
        name="delivery_status",
    )
    delivery_status.drop(op.get_bind(), checkfirst=True)

    notification_category = postgresql.ENUM(
        "OTP",
        "RIDE",
        "MARKETING",
        name="notification_category",
    )
    notification_category.drop(op.get_bind(), checkfirst=True)

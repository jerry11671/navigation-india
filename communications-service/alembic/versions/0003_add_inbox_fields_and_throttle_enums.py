from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typname = 'notification_category'
                  AND e.enumlabel = 'INFO'
            ) THEN
                ALTER TYPE notification_category ADD VALUE 'INFO';
            END IF;

            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typname = 'notification_category'
                  AND e.enumlabel = 'PROMO'
            ) THEN
                ALTER TYPE notification_category ADD VALUE 'PROMO';
            END IF;
        END $$;
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typname = 'delivery_status'
                  AND e.enumlabel = 'READ'
            ) THEN
                ALTER TYPE delivery_status ADD VALUE 'READ';
            END IF;

            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typname = 'delivery_status'
                  AND e.enumlabel = 'SKIPPED_THROTTLE'
            ) THEN
                ALTER TYPE delivery_status ADD VALUE 'SKIPPED_THROTTLE';
            END IF;
        END $$;
        """
    )

    op.add_column("notification_logs", sa.Column("read_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("notification_logs", sa.Column("delivery_latency_ms", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("notification_logs", "delivery_latency_ms")
    op.drop_column("notification_logs", "read_at")

    bind = op.get_bind()

    newer_category_count = int(
        bind.execute(sa.text("SELECT COUNT(1) FROM notification_logs WHERE category IN ('INFO','PROMO')"))
        .scalar()
        or 0
    )
    if newer_category_count > 0:
        raise RuntimeError("Cannot downgrade: notification_logs contains INFO or PROMO category values")

    newer_status_count = int(
        bind.execute(sa.text("SELECT COUNT(1) FROM notification_logs WHERE delivery_status IN ('READ','SKIPPED_THROTTLE')"))
        .scalar()
        or 0
    )
    if newer_status_count > 0:
        raise RuntimeError("Cannot downgrade: notification_logs contains READ or SKIPPED_THROTTLE delivery_status values")

    op.execute("ALTER TYPE notification_category RENAME TO notification_category_old")

    notification_category = postgresql.ENUM(
        "OTP",
        "RIDE",
        "MARKETING",
        "CRITICAL",
        name="notification_category",
    )
    notification_category.create(op.get_bind(), checkfirst=True)

    op.execute(
        "ALTER TABLE notification_logs ALTER COLUMN category TYPE notification_category USING category::text::notification_category"
    )

    op.execute("DROP TYPE notification_category_old")

    op.execute("ALTER TYPE delivery_status RENAME TO delivery_status_old")

    delivery_status = postgresql.ENUM(
        "QUEUED",
        "SENT",
        "DELIVERED",
        "CLICKED",
        "FAILED",
        name="delivery_status",
    )
    delivery_status.create(op.get_bind(), checkfirst=True)

    op.execute(
        "ALTER TABLE notification_logs ALTER COLUMN delivery_status TYPE delivery_status USING delivery_status::text::delivery_status"
    )

    op.execute("DROP TYPE delivery_status_old")

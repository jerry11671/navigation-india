from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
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
                  AND e.enumlabel = 'CRITICAL'
            ) THEN
                ALTER TYPE notification_category ADD VALUE 'CRITICAL';
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    critical_count = int(
        bind.execute(sa.text("SELECT COUNT(1) FROM notification_logs WHERE category = 'CRITICAL'"))
        .scalar()
        or 0
    )
    if critical_count > 0:
        raise RuntimeError("Cannot downgrade: notification_logs contains CRITICAL category values")

    op.execute("ALTER TYPE notification_category RENAME TO notification_category_old")

    notification_category = postgresql.ENUM(
        "OTP",
        "RIDE",
        "MARKETING",
        name="notification_category",
    )
    notification_category.create(op.get_bind(), checkfirst=True)

    op.execute(
        "ALTER TABLE notification_logs ALTER COLUMN category TYPE notification_category USING category::text::notification_category"
    )

    op.execute("DROP TYPE notification_category_old")

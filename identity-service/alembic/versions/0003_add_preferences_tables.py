from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "driver_preferences",
        sa.Column("user_id", sa.String(length=128), primary_key=True, nullable=False),
        sa.Column(
            "auto_bid_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("min_profit_margin", sa.Float(), nullable=True),
    )

    op.create_table(
        "rider_preferences",
        sa.Column("user_id", sa.String(length=128), primary_key=True, nullable=False),
        sa.Column(
            "auto_bid_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("min_profit_margin", sa.Float(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("rider_preferences")
    op.drop_table("driver_preferences")

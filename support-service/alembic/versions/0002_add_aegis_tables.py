from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum type with IF NOT EXISTS
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE claim_status AS ENUM ('OPEN', 'VERIFIED', 'APPROVED', 'REJECTED', 'PAID');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    claim_status = postgresql.ENUM(
        "OPEN",
        "VERIFIED",
        "APPROVED",
        "REJECTED",
        "PAID",
        name="claim_status",
        create_type=False,  # Don't create, already exists
    )

    op.create_table(
        "insurance_policies",
        sa.Column("policy_id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("provider_name", sa.String(length=128), nullable=False),
        sa.Column("coverage_cap", sa.Numeric(12, 2), nullable=False),
        sa.Column("api_config", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    op.create_table(
        "incident_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("ride_id", sa.String(length=128), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column(
            "gps_location",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "evidence_urls",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_incident_reports_ride_id", "incident_reports", ["ride_id"], unique=False)

    op.create_table(
        "claim_cases",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", claim_status, nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column("l2_verifier_id", sa.String(length=128), nullable=True),
        sa.Column("l2_decision_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("l3_approver_id", sa.String(length=128), nullable=True),
        sa.Column("l3_decision_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("payout_amount", sa.Numeric(12, 2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["incident_id"], ["incident_reports.id"], name="fk_claim_cases_incident_id"),
        sa.UniqueConstraint("incident_id", name="uq_claim_cases_incident_id"),
    )
    op.create_index("ix_claim_cases_status", "claim_cases", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_claim_cases_status", table_name="claim_cases")
    op.drop_table("claim_cases")

    op.drop_index("ix_incident_reports_ride_id", table_name="incident_reports")
    op.drop_table("incident_reports")

    op.drop_table("insurance_policies")

    claim_status = postgresql.ENUM(
        "OPEN",
        "VERIFIED",
        "APPROVED",
        "REJECTED",
        "PAID",
        name="claim_status",
    )
    claim_status.drop(op.get_bind(), checkfirst=True)

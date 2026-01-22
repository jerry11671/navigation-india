from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Use raw SQL to create enum only if it doesn't exist
    # checkfirst=True doesn't work reliably with asyncpg
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE grant_effect AS ENUM ('ALLOW', 'DENY');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    grant_effect_enum = sa.Enum("ALLOW", "DENY", name="grant_effect", create_type=False)

    op.create_table(
        "roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("is_immutable", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("path", sa.String(length=1024), nullable=False),
        sa.ForeignKeyConstraint(["parent_id"], ["roles.id"], name="fk_roles_parent_id_roles"),
    )
    op.create_index("ix_roles_slug", "roles", ["slug"], unique=True)
    op.create_index("ix_roles_parent_id", "roles", ["parent_id"], unique=False)
    op.create_index("ix_roles_path", "roles", ["path"], unique=False)

    op.create_table(
        "permissions",
        sa.Column("slug", sa.String(length=256), primary_key=True, nullable=False),
        sa.Column("description", sa.String(length=512), nullable=False),
    )

    op.create_table(
        "role_grants",
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("permission_slug", sa.String(length=256), nullable=False),
        sa.Column("effect", postgresql.ENUM("ALLOW", "DENY", name="grant_effect", create_type=False), nullable=False),
        sa.Column(
            "conditions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name="fk_role_grants_role_id_roles",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["permission_slug"],
            ["permissions.slug"],
            name="fk_role_grants_permission_slug_permissions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("role_id", "permission_slug", name="pk_role_grants"),
    )

    op.create_table(
        "user_bindings",
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name="fk_user_bindings_role_id_roles",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "role_id", name="pk_user_bindings"),
    )
    op.create_index("ix_user_bindings_role_id", "user_bindings", ["role_id"], unique=False)

    op.create_table(
        "sod_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column(
            "conflicting_permissions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("actor_id", sa.String(length=128), nullable=False),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("target_resource", sa.String(length=256), nullable=False),
        sa.Column(
            "changes",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.create_index("ix_audit_logs_timestamp", "audit_logs", ["timestamp"], unique=False)
    op.create_index("ix_audit_logs_actor_id", "audit_logs", ["actor_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_actor_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_timestamp", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_table("sod_policies")

    op.drop_index("ix_user_bindings_role_id", table_name="user_bindings")
    op.drop_table("user_bindings")

    op.drop_table("role_grants")
    op.drop_table("permissions")

    op.drop_index("ix_roles_path", table_name="roles")
    op.drop_index("ix_roles_parent_id", table_name="roles")
    op.drop_index("ix_roles_slug", table_name="roles")
    op.drop_table("roles")

    grant_effect_enum = sa.Enum("ALLOW", "DENY", name="grant_effect")
    grant_effect_enum.drop(op.get_bind(), checkfirst=True)

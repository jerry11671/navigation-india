"""Add webhook configuration table

Revision ID: 0003
Revises: 0002
Create Date: 2026-01-20

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'webhook_configs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('service_name', sa.String(128), nullable=False, unique=True, comment='e.g. msg91, twilio, firebase'),
        sa.Column('webhook_path', sa.String(256), nullable=False, comment='e.g. /webhooks/msg91/otp-status'),
        sa.Column('is_active', sa.Boolean, nullable=False, default=True),
        sa.Column('auth_type', sa.String(32), nullable=False, default='none', comment='none, header, hmac, basic'),
        sa.Column('auth_config', JSONB, nullable=False, default={}, comment='Auth headers, keys, etc.'),
        sa.Column('metadata', JSONB, nullable=False, default={}, comment='Additional service-specific config'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.Column('created_by', sa.String(128), nullable=True),
        sa.Column('notes', sa.Text, nullable=True),
    )
    
    op.create_index('ix_webhook_configs_service_name', 'webhook_configs', ['service_name'])
    op.create_index('ix_webhook_configs_is_active', 'webhook_configs', ['is_active'])


def downgrade() -> None:
    op.drop_index('ix_webhook_configs_is_active')
    op.drop_index('ix_webhook_configs_service_name')
    op.drop_table('webhook_configs')

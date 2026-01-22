"""Support and refund tables

Revision ID: 002
Revises: 001
Create Date: 2026-01-21

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Support Sessions
    op.create_table(
        'support_sessions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.String(255), nullable=False, unique=True),
        sa.Column('agent_id', sa.Integer(), nullable=False),
        sa.Column('agent_level', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('otp_hash', sa.String(255)),
        sa.Column('otp_expiry', sa.DateTime()),
        sa.Column('session_start', sa.DateTime(), nullable=False),
        sa.Column('session_end', sa.DateTime()),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('ip_address', sa.String(50)),
        sa.Column('user_agent', sa.String(500)),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_support_session_id', 'support_sessions', ['session_id'])
    op.create_index('idx_support_agent', 'support_sessions', ['agent_id'])
    op.create_index('idx_support_customer', 'support_sessions', ['customer_id'])
    op.create_index('idx_support_active', 'support_sessions', ['is_active'])

    # Support Action Log (Immutable)
    op.create_table(
        'support_action_log',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('session_id', sa.String(255), nullable=False),
        sa.Column('agent_id', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('action_type', sa.String(100), nullable=False),
        sa.Column('action_data', postgresql.JSONB(), nullable=False),
        sa.Column('data_accessed', postgresql.JSONB()),
        sa.Column('ip_address', sa.String(50)),
        sa.Column('timestamp', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('retention_until', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_support_log_session', 'support_action_log', ['session_id'])
    op.create_index('idx_support_log_agent', 'support_action_log', ['agent_id'])
    op.create_index('idx_support_log_timestamp', 'support_action_log', ['timestamp'])
    op.create_index('idx_support_log_retention', 'support_action_log', ['retention_until'])

    # Refund Requests
    op.create_table(
        'refund_requests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('request_id', sa.String(255), nullable=False, unique=True),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('ride_id', sa.Integer()),
        sa.Column('membership_id', sa.Integer()),
        sa.Column('refund_type', sa.String(50), nullable=False),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('evidence', postgresql.JSONB()),
        sa.Column('status', sa.String(50), nullable=False, default='PENDING'),
        sa.Column('submitted_by_agent_id', sa.Integer(), nullable=False),
        sa.Column('submitted_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('approved_by_agent_id', sa.Integer()),
        sa.Column('approved_at', sa.DateTime()),
        sa.Column('rejection_reason', sa.Text()),
        sa.Column('processed_at', sa.DateTime()),
        sa.Column('refund_transaction_id', sa.String(255)),
        sa.Column('ml_risk_score', sa.Numeric(5, 4), default=0.0),
        sa.Column('fraud_flags', postgresql.JSONB()),
        sa.Column('auto_approved', sa.Boolean(), default=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['membership_id'], ['gold_premium_memberships.id'])
    )
    op.create_index('idx_refund_request_id', 'refund_requests', ['request_id'])
    op.create_index('idx_refund_customer', 'refund_requests', ['customer_id'])
    op.create_index('idx_refund_status', 'refund_requests', ['status'])
    op.create_index('idx_refund_amount', 'refund_requests', ['amount'])
    op.create_index('idx_refund_submitted', 'refund_requests', ['submitted_at'])

    # System Audit Log (Immutable - 7 Year Retention)
    op.create_table(
        'system_audit_log',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('event_category', sa.String(50), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('actor_id', sa.Integer()),
        sa.Column('actor_type', sa.String(50)),
        sa.Column('entity_type', sa.String(50)),
        sa.Column('entity_id', sa.Integer()),
        sa.Column('event_data', postgresql.JSONB(), nullable=False),
        sa.Column('ip_address', sa.String(50)),
        sa.Column('user_agent', sa.String(500)),
        sa.Column('severity', sa.String(20), default='INFO'),
        sa.Column('timestamp', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('retention_until', sa.DateTime(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), default=False),
        sa.Column('checksum', sa.String(64)),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_system_audit_category', 'system_audit_log', ['event_category'])
    op.create_index('idx_system_audit_type', 'system_audit_log', ['event_type'])
    op.create_index('idx_system_audit_actor', 'system_audit_log', ['actor_id'])
    op.create_index('idx_system_audit_entity', 'system_audit_log', ['entity_type', 'entity_id'])
    op.create_index('idx_system_audit_timestamp', 'system_audit_log', ['timestamp'])
    op.create_index('idx_system_audit_retention', 'system_audit_log', ['retention_until'])
    
    # Prevent deletion on audit tables
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_audit_deletion()
        RETURNS TRIGGER AS $$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION 'Audit log deletion prohibited. Mark as deleted instead.';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    
    op.execute("""
        CREATE TRIGGER prevent_poa_audit_delete
        BEFORE DELETE ON poa_audit_log
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_deletion();
    """)
    
    op.execute("""
        CREATE TRIGGER prevent_support_log_delete
        BEFORE DELETE ON support_action_log
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_deletion();
    """)
    
    op.execute("""
        CREATE TRIGGER prevent_system_audit_delete
        BEFORE DELETE ON system_audit_log
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_deletion();
    """)

def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS prevent_system_audit_delete ON system_audit_log")
    op.execute("DROP TRIGGER IF EXISTS prevent_support_log_delete ON support_action_log")
    op.execute("DROP TRIGGER IF EXISTS prevent_poa_audit_delete ON poa_audit_log")
    op.execute("DROP FUNCTION IF EXISTS prevent_audit_deletion()")
    op.drop_table('system_audit_log')
    op.drop_table('refund_requests')
    op.drop_table('support_action_log')
    op.drop_table('support_sessions')

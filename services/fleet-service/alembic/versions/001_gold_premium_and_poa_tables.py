"""Gold Premium and POA tables

Revision ID: 001
Revises: 
Create Date: 2026-01-21

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Vehicle Types Taxonomy
    op.create_table(
        'vehicle_types',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('category', sa.String(50), nullable=False),
        sa.Column('type_name', sa.String(100), nullable=False),
        sa.Column('base_fare', sa.Numeric(10, 2), nullable=False),
        sa.Column('per_km_rate', sa.Numeric(10, 2), nullable=False),
        sa.Column('per_minute_rate', sa.Numeric(10, 2), nullable=False),
        sa.Column('min_fare', sa.Numeric(10, 2), nullable=False),
        sa.Column('seating_capacity', sa.Integer(), nullable=False),
        sa.Column('luggage_capacity', sa.Integer(), nullable=False),
        sa.Column('phase', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('type_name')
    )
    op.create_index('idx_vehicle_types_category', 'vehicle_types', ['category'])
    op.create_index('idx_vehicle_types_phase', 'vehicle_types', ['phase'])

    # Gold Premium Membership
    op.create_table(
        'gold_premium_memberships',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('vehicle_count', sa.Integer(), nullable=False),
        sa.Column('total_amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('payment_status', sa.String(50), nullable=False),
        sa.Column('payment_id', sa.String(255)),
        sa.Column('is_expedited', sa.Boolean(), default=False),
        sa.Column('expedite_amount', sa.Numeric(10, 2)),
        sa.Column('application_date', sa.DateTime(), nullable=False),
        sa.Column('auto_approve_date', sa.DateTime()),
        sa.Column('approved_date', sa.DateTime()),
        sa.Column('approved_by', sa.Integer()),
        sa.Column('expiry_date', sa.DateTime()),
        sa.Column('renewal_date', sa.DateTime()),
        sa.Column('admin_notes', sa.Text()),
        sa.Column('rejection_reason', sa.Text()),
        sa.Column('ml_risk_score', sa.Numeric(5, 4), default=0.0),
        sa.Column('fraud_flags', postgresql.JSONB()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_gold_owner', 'gold_premium_memberships', ['owner_id'])
    op.create_index('idx_gold_status', 'gold_premium_memberships', ['status'])
    op.create_index('idx_gold_auto_approve', 'gold_premium_memberships', ['auto_approve_date'])

    # Vehicle Registration
    op.create_table(
        'vehicle_registrations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('membership_id', sa.Integer()),
        sa.Column('vehicle_type_id', sa.Integer(), nullable=False),
        sa.Column('registration_number', sa.String(50), nullable=False),
        sa.Column('manufacturer', sa.String(100)),
        sa.Column('model', sa.String(100)),
        sa.Column('year', sa.Integer()),
        sa.Column('color', sa.String(50)),
        sa.Column('digilocker_rc_verified', sa.Boolean(), default=False),
        sa.Column('digilocker_fitness_verified', sa.Boolean(), default=False),
        sa.Column('digilocker_insurance_verified', sa.Boolean(), default=False),
        sa.Column('fitness_expiry', sa.Date()),
        sa.Column('insurance_expiry', sa.Date()),
        sa.Column('permit_number', sa.String(100)),
        sa.Column('permit_expiry', sa.Date()),
        sa.Column('verification_status', sa.String(50), default='PENDING'),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['membership_id'], ['gold_premium_memberships.id']),
        sa.ForeignKeyConstraint(['vehicle_type_id'], ['vehicle_types.id']),
        sa.UniqueConstraint('registration_number')
    )
    op.create_index('idx_vehicle_owner', 'vehicle_registrations', ['owner_id'])
    op.create_index('idx_vehicle_membership', 'vehicle_registrations', ['membership_id'])

    # Power of Attorney Delegations
    op.create_table(
        'poa_delegations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('driver_id', sa.Integer(), nullable=False),
        sa.Column('vehicle_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('delegation_start', sa.DateTime(), nullable=False),
        sa.Column('delegation_end', sa.DateTime(), nullable=False),
        sa.Column('proposed_at', sa.DateTime(), nullable=False),
        sa.Column('driver_accepted_at', sa.DateTime()),
        sa.Column('driver_rejected_at', sa.DateTime()),
        sa.Column('cancelled_at', sa.DateTime()),
        sa.Column('cancelled_by', sa.Integer()),
        sa.Column('cancellation_reason', sa.Text()),
        sa.Column('penalty_amount', sa.Numeric(10, 2), default=0.0),
        sa.Column('commission_rate', sa.Numeric(5, 2), default=0.0),
        sa.Column('liability_terms', sa.Text()),
        sa.Column('owner_device_fingerprint', sa.String(255)),
        sa.Column('driver_device_fingerprint', sa.String(255)),
        sa.Column('owner_ip', sa.String(50)),
        sa.Column('driver_ip', sa.String(50)),
        sa.Column('digital_signature_owner', sa.Text()),
        sa.Column('digital_signature_driver', sa.Text()),
        sa.Column('ml_fraud_score', sa.Numeric(5, 4), default=0.0),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicle_registrations.id'])
    )
    op.create_index('idx_poa_owner', 'poa_delegations', ['owner_id'])
    op.create_index('idx_poa_driver', 'poa_delegations', ['driver_id'])
    op.create_index('idx_poa_vehicle', 'poa_delegations', ['vehicle_id'])
    op.create_index('idx_poa_status', 'poa_delegations', ['status'])
    op.create_index('idx_poa_dates', 'poa_delegations', ['delegation_start', 'delegation_end'])

    # POA Audit Log (Immutable)
    op.create_table(
        'poa_audit_log',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('delegation_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('actor_id', sa.Integer(), nullable=False),
        sa.Column('actor_type', sa.String(50), nullable=False),
        sa.Column('event_data', postgresql.JSONB(), nullable=False),
        sa.Column('ip_address', sa.String(50)),
        sa.Column('user_agent', sa.String(500)),
        sa.Column('device_fingerprint', sa.String(255)),
        sa.Column('timestamp', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('retention_until', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['delegation_id'], ['poa_delegations.id'])
    )
    op.create_index('idx_audit_delegation', 'poa_audit_log', ['delegation_id'])
    op.create_index('idx_audit_timestamp', 'poa_audit_log', ['timestamp'])
    op.create_index('idx_audit_retention', 'poa_audit_log', ['retention_until'])

    # Validation Results
    op.create_table(
        'validation_results',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('vehicle_id', sa.Integer(), nullable=False),
        sa.Column('validation_type', sa.String(50), nullable=False),
        sa.Column('digilocker_doc_id', sa.String(255)),
        sa.Column('validation_status', sa.String(50), nullable=False),
        sa.Column('document_metadata', postgresql.JSONB()),
        sa.Column('expiry_date', sa.Date()),
        sa.Column('validated_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('next_check_date', sa.Date()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicle_registrations.id'])
    )
    op.create_index('idx_validation_vehicle', 'validation_results', ['vehicle_id'])
    op.create_index('idx_validation_type', 'validation_results', ['validation_type'])
    op.create_index('idx_validation_expiry', 'validation_results', ['expiry_date'])

    # Membership Privileges
    op.create_table(
        'membership_privileges',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('privilege_name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('privilege_name')
    )

    # Pricing Configuration
    op.create_table(
        'membership_pricing',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('pricing_type', sa.String(50), nullable=False),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('currency', sa.String(3), default='INR'),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('effective_from', sa.DateTime(), nullable=False),
        sa.Column('effective_until', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_pricing_type', 'membership_pricing', ['pricing_type'])
    op.create_index('idx_pricing_active', 'membership_pricing', ['is_active', 'effective_from'])

def downgrade() -> None:
    op.drop_table('membership_pricing')
    op.drop_table('membership_privileges')
    op.drop_table('validation_results')
    op.drop_table('poa_audit_log')
    op.drop_table('poa_delegations')
    op.drop_table('vehicle_registrations')
    op.drop_table('gold_premium_memberships')
    op.drop_table('vehicle_types')

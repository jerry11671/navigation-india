"""
Driver Verification Schema

CLO: Legal compliance with MVA regulations
CHRO: Driver onboarding workflow
CDO: Data governance and audit trail
CSO: Document security and PII protection

Revision ID: 0002
Revises: 0001
Create Date: 2026-01-15 23:33:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID


revision = '0002b'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Driver Documents table
    op.create_table(
        'driver_documents',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('driver_id', sa.String(100), nullable=False, index=True),
        sa.Column('document_type', sa.String(50), nullable=False),
        sa.Column('document_number', sa.String(100), nullable=False),
        sa.Column('verification_status', sa.String(50), nullable=False, server_default='PENDING'),
        
        # Document details
        sa.Column('holder_name', sa.String(200), nullable=False),
        sa.Column('dob', sa.String(20)),
        sa.Column('issue_date', sa.String(20)),
        sa.Column('expiry_date', sa.String(20)),
        sa.Column('issuing_authority', sa.String(200)),
        
        # Security
        sa.Column('checksum', sa.String(64), nullable=False),
        sa.Column('raw_data_encrypted', sa.Text),  # AES-256-GCM encrypted JSON
        
        # Verification metadata
        sa.Column('verified_at', sa.DateTime(timezone=True)),
        sa.Column('verified_by', sa.String(100)),
        sa.Column('verification_method', sa.String(50)),  # DIGILOCKER, MANUAL, etc.
        sa.Column('failure_reason', sa.Text),
        
        # Audit
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('created_by', sa.String(100)),
        
        # Constraints
        sa.UniqueConstraint('driver_id', 'document_type', name='uq_driver_document_type'),
    )
    
    # Indexes for performance
    op.create_index('idx_driver_docs_status', 'driver_documents', ['verification_status'])
    op.create_index('idx_driver_docs_expiry', 'driver_documents', ['expiry_date'])
    op.create_index('idx_driver_docs_checksum', 'driver_documents', ['checksum'])
    
    # Document Verification Audit Log
    op.create_table(
        'driver_verification_audit',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('driver_id', sa.String(100), nullable=False, index=True),
        sa.Column('document_id', UUID(as_uuid=True), nullable=False),
        sa.Column('event_type', sa.String(50), nullable=False),
        sa.Column('old_status', sa.String(50)),
        sa.Column('new_status', sa.String(50)),
        sa.Column('metadata', JSONB),
        sa.Column('performed_by', sa.String(100)),
        sa.Column('ip_address', sa.String(50)),
        sa.Column('user_agent', sa.String(500)),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    
    op.create_index('idx_audit_driver', 'driver_verification_audit', ['driver_id'])
    op.create_index('idx_audit_document', 'driver_verification_audit', ['document_id'])
    op.create_index('idx_audit_event', 'driver_verification_audit', ['event_type'])
    op.create_index('idx_audit_timestamp', 'driver_verification_audit', ['timestamp'])
    
    # Driver Verification Status (aggregate view)
    op.create_table(
        'driver_verification_status',
        sa.Column('driver_id', sa.String(100), primary_key=True),
        sa.Column('overall_status', sa.String(50), nullable=False, server_default='INCOMPLETE'),
        sa.Column('dl_verified', sa.Boolean, server_default='false'),
        sa.Column('rc_verified', sa.Boolean, server_default='false'),
        sa.Column('aadhaar_verified', sa.Boolean, server_default='false'),
        sa.Column('background_check_status', sa.String(50)),
        
        # Compliance flags
        sa.Column('is_suspended', sa.Boolean, server_default='false'),
        sa.Column('suspension_reason', sa.String(200)),
        sa.Column('suspended_at', sa.DateTime(timezone=True)),
        sa.Column('can_accept_rides', sa.Boolean, server_default='false'),
        
        # Expiry tracking
        sa.Column('next_expiry_date', sa.String(20)),
        sa.Column('next_expiry_document', sa.String(50)),
        sa.Column('expiry_reminder_sent', sa.Boolean, server_default='false'),
        
        # Timestamps
        sa.Column('verification_completed_at', sa.DateTime(timezone=True)),
        sa.Column('last_checked_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    op.create_index('idx_verification_status', 'driver_verification_status', ['overall_status'])
    op.create_index('idx_verification_suspended', 'driver_verification_status', ['is_suspended'])
    op.create_index('idx_verification_can_ride', 'driver_verification_status', ['can_accept_rides'])
    op.create_index('idx_verification_next_expiry', 'driver_verification_status', ['next_expiry_date'])
    
    # DigiLocker API Audit (for rate limiting and monitoring)
    op.create_table(
        'digilocker_api_audit',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('request_id', sa.String(100)),
        sa.Column('driver_id', sa.String(100)),
        sa.Column('document_type', sa.String(50), nullable=False),
        sa.Column('document_number', sa.String(100)),
        sa.Column('status_code', sa.Integer),
        sa.Column('response_time_ms', sa.Integer),
        sa.Column('error_message', sa.Text),
        sa.Column('rate_limited', sa.Boolean, server_default='false'),
        sa.Column('circuit_breaker_open', sa.Boolean, server_default='false'),
        sa.Column('retry_count', sa.Integer, server_default='0'),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    
    op.create_index('idx_digilocker_audit_timestamp', 'digilocker_api_audit', ['timestamp'])
    op.create_index('idx_digilocker_audit_driver', 'digilocker_api_audit', ['driver_id'])
    op.create_index('idx_digilocker_audit_status', 'digilocker_api_audit', ['status_code'])
    
    # Document Expiry Monitoring Queue
    op.create_table(
        'document_expiry_queue',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('driver_id', sa.String(100), nullable=False),
        sa.Column('document_id', UUID(as_uuid=True), nullable=False),
        sa.Column('document_type', sa.String(50), nullable=False),
        sa.Column('expiry_date', sa.String(20), nullable=False),
        sa.Column('days_until_expiry', sa.Integer, nullable=False),
        sa.Column('reminder_sent', sa.Boolean, server_default='false'),
        sa.Column('reminder_sent_at', sa.DateTime(timezone=True)),
        sa.Column('suspension_triggered', sa.Boolean, server_default='false'),
        sa.Column('suspension_triggered_at', sa.DateTime(timezone=True)),
        sa.Column('processed', sa.Boolean, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    
    op.create_index('idx_expiry_queue_driver', 'document_expiry_queue', ['driver_id'])
    op.create_index('idx_expiry_queue_days', 'document_expiry_queue', ['days_until_expiry'])
    op.create_index('idx_expiry_queue_processed', 'document_expiry_queue', ['processed'])


def downgrade() -> None:
    op.drop_table('document_expiry_queue')
    op.drop_table('digilocker_api_audit')
    op.drop_table('driver_verification_status')
    op.drop_table('driver_verification_audit')
    op.drop_table('driver_documents')

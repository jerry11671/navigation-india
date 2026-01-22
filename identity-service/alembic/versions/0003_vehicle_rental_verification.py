"""
Vehicle Rental Verification Schema

Handles rented/leased vehicle documentation and verification.

Revision ID: 0003
Revises: 0002
Create Date: 2026-01-16 10:07:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID


revision = '0003c'
down_revision = '0003b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Vehicle Ownership Records
    op.create_table(
        'vehicle_ownership',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('driver_id', sa.String(100), nullable=False, index=True),
        sa.Column('vehicle_rc_number', sa.String(50), nullable=False, unique=True),
        sa.Column('ownership_type', sa.String(50), nullable=False),
        
        # Vehicle details
        sa.Column('vehicle_make', sa.String(100)),
        sa.Column('vehicle_model', sa.String(100)),
        sa.Column('vehicle_year', sa.Integer),
        sa.Column('vehicle_type', sa.String(50)),
        sa.Column('registration_state', sa.String(50)),
        
        # Ownership verification
        sa.Column('verification_status', sa.String(50), nullable=False, server_default='PENDING'),
        sa.Column('verified_at', sa.DateTime(timezone=True)),
        sa.Column('verified_by', sa.String(100)),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Rental Agreement Documents
    op.create_table(
        'rental_agreements',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('driver_id', sa.String(100), nullable=False, index=True),
        sa.Column('vehicle_rc_number', sa.String(50), nullable=False),
        sa.Column('ownership_type', sa.String(50), nullable=False),
        
        # Owner details
        sa.Column('owner_name', sa.String(200), nullable=False),
        sa.Column('owner_phone', sa.String(20)),
        sa.Column('owner_aadhaar_number', sa.String(20)),
        sa.Column('owner_dl_number', sa.String(50)),
        sa.Column('owner_address', sa.Text),
        
        # Rental details
        sa.Column('rental_start_date', sa.String(20)),
        sa.Column('rental_end_date', sa.String(20)),
        sa.Column('rental_validity_months', sa.Integer),
        sa.Column('monthly_rental_amount', sa.Numeric(10, 2)),
        sa.Column('security_deposit', sa.Numeric(10, 2)),
        
        # Agreement details
        sa.Column('agreement_number', sa.String(100)),
        sa.Column('agreement_date', sa.String(20)),
        sa.Column('notary_details', sa.Text),
        
        # Verification
        sa.Column('verification_status', sa.String(50), nullable=False, server_default='PENDING'),
        sa.Column('verified_at', sa.DateTime(timezone=True)),
        sa.Column('verified_by', sa.String(100)),
        sa.Column('rejection_reason', sa.Text),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Rental Documents (POA, Consent Letters, etc.)
    op.create_table(
        'rental_documents',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('rental_agreement_id', UUID(as_uuid=True), nullable=False),
        sa.Column('driver_id', sa.String(100), nullable=False, index=True),
        sa.Column('document_type', sa.String(50), nullable=False),
        
        # Document details
        sa.Column('document_number', sa.String(100)),
        sa.Column('document_date', sa.String(20)),
        sa.Column('file_path', sa.String(500)),
        sa.Column('file_hash', sa.String(64)),
        
        # Lawyer attestation
        sa.Column('lawyer_attested', sa.Boolean, server_default='false'),
        sa.Column('lawyer_name', sa.String(200)),
        sa.Column('lawyer_bar_council_number', sa.String(50)),
        sa.Column('lawyer_contact', sa.String(20)),
        sa.Column('attestation_date', sa.String(20)),
        sa.Column('attestation_verified', sa.Boolean, server_default='false'),
        
        # Notarization
        sa.Column('notarized', sa.Boolean, server_default='false'),
        sa.Column('notary_name', sa.String(200)),
        sa.Column('notary_registration_number', sa.String(50)),
        sa.Column('notarization_date', sa.String(20)),
        
        # Verification
        sa.Column('verification_status', sa.String(50), nullable=False, server_default='PENDING'),
        sa.Column('verified_at', sa.DateTime(timezone=True)),
        sa.Column('verified_by', sa.String(100)),
        sa.Column('verification_notes', sa.Text),
        
        # Expiry tracking
        sa.Column('expiry_date', sa.String(20)),
        sa.Column('renewal_reminder_sent', sa.Boolean, server_default='false'),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Owner Consent Verification
    op.create_table(
        'owner_consent_verification',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('rental_agreement_id', UUID(as_uuid=True), nullable=False),
        sa.Column('driver_id', sa.String(100), nullable=False),
        sa.Column('owner_name', sa.String(200), nullable=False),
        sa.Column('owner_phone', sa.String(20), nullable=False),
        
        # Consent verification
        sa.Column('consent_given', sa.Boolean, server_default='false'),
        sa.Column('consent_verified_via', sa.String(50)),  # PHONE, EMAIL, IN_PERSON
        sa.Column('verification_call_recording', sa.String(500)),
        sa.Column('consent_timestamp', sa.DateTime(timezone=True)),
        sa.Column('verified_by_admin', sa.String(100)),
        
        # Owner identity verification
        sa.Column('owner_aadhaar_verified', sa.Boolean, server_default='false'),
        sa.Column('owner_dl_verified', sa.Boolean, server_default='false'),
        sa.Column('owner_identity_confirmed', sa.Boolean, server_default='false'),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Manual Verification Queue
    op.create_table(
        'rental_verification_queue',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('driver_id', sa.String(100), nullable=False, index=True),
        sa.Column('rental_agreement_id', UUID(as_uuid=True)),
        sa.Column('priority', sa.String(20), server_default='NORMAL'),
        sa.Column('verification_type', sa.String(50), nullable=False),
        
        # Assignment
        sa.Column('assigned_to', sa.String(100)),
        sa.Column('assigned_at', sa.DateTime(timezone=True)),
        sa.Column('status', sa.String(50), nullable=False, server_default='PENDING'),
        
        # Resolution
        sa.Column('resolved_at', sa.DateTime(timezone=True)),
        sa.Column('resolution', sa.String(50)),
        sa.Column('resolution_notes', sa.Text),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Indexes
    op.create_index('idx_vehicle_ownership_driver', 'vehicle_ownership', ['driver_id'])
    op.create_index('idx_vehicle_ownership_rc', 'vehicle_ownership', ['vehicle_rc_number'])
    op.create_index('idx_vehicle_ownership_status', 'vehicle_ownership', ['verification_status'])
    
    op.create_index('idx_rental_agreements_driver', 'rental_agreements', ['driver_id'])
    op.create_index('idx_rental_agreements_rc', 'rental_agreements', ['vehicle_rc_number'])
    op.create_index('idx_rental_agreements_status', 'rental_agreements', ['verification_status'])
    op.create_index('idx_rental_agreements_expiry', 'rental_agreements', ['rental_end_date'])
    
    op.create_index('idx_rental_documents_agreement', 'rental_documents', ['rental_agreement_id'])
    op.create_index('idx_rental_documents_type', 'rental_documents', ['document_type'])
    op.create_index('idx_rental_documents_status', 'rental_documents', ['verification_status'])
    op.create_index('idx_rental_documents_expiry', 'rental_documents', ['expiry_date'])
    
    op.create_index('idx_owner_consent_agreement', 'owner_consent_verification', ['rental_agreement_id'])
    op.create_index('idx_owner_consent_driver', 'owner_consent_verification', ['driver_id'])
    
    op.create_index('idx_verification_queue_status', 'rental_verification_queue', ['status'])
    op.create_index('idx_verification_queue_assigned', 'rental_verification_queue', ['assigned_to'])


def downgrade() -> None:
    op.drop_table('rental_verification_queue')
    op.drop_table('owner_consent_verification')
    op.drop_table('rental_documents')
    op.drop_table('rental_agreements')
    op.drop_table('vehicle_ownership')

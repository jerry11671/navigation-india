"""Add field marketing representatives system

Revision ID: 0003
Revises: 0002
Create Date: 2026-01-16 09:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0003b'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Field Marketing Representatives table
    op.create_table(
        'field_marketing_reps',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('rep_id', sa.String(128), nullable=False, unique=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('phone', sa.String(20), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=False),
        sa.Column('status', sa.String(32), nullable=False, default='PENDING_VERIFICATION'),
        sa.Column('employment_type', sa.String(32), nullable=False, default='PART_TIME_CONTRACTOR'),
        
        # DigiLocker verification
        sa.Column('digilocker_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('digilocker_id', sa.String(128), nullable=True),
        sa.Column('aadhaar_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('pan_verified', sa.Boolean(), nullable=False, default=False),
        
        # Educational qualifications
        sa.Column('tenth_standard_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('tenth_standard_doc_id', sa.String(128), nullable=True),
        sa.Column('twelfth_standard_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('twelfth_standard_doc_id', sa.String(128), nullable=True),
        sa.Column('diploma_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('diploma_doc_id', sa.String(128), nullable=True),
        sa.Column('degree_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('degree_doc_id', sa.String(128), nullable=True),
        
        # Background check
        sa.Column('background_check_status', sa.String(32), nullable=False, default='PENDING'),
        sa.Column('background_check_completed_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('background_check_notes', sa.Text(), nullable=True),
        
        # Access control
        sa.Column('portal_access_enabled', sa.Boolean(), nullable=False, default=False),
        sa.Column('first_login_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('last_login_at', sa.TIMESTAMP(), nullable=True),
        
        # Referral code
        sa.Column('referral_code', sa.String(32), nullable=False, unique=True),
        
        # Timestamps
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('terminated_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('termination_reason', sa.Text(), nullable=True),
        
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_field_reps_status', 'field_marketing_reps', ['status'])
    op.create_index('idx_field_reps_referral_code', 'field_marketing_reps', ['referral_code'])
    op.create_index('idx_field_reps_email', 'field_marketing_reps', ['email'])
    
    # Weekly targets table
    op.create_table(
        'field_rep_weekly_targets',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('rep_id', sa.String(128), nullable=False),
        sa.Column('week_start_date', sa.Date(), nullable=False),
        sa.Column('week_end_date', sa.Date(), nullable=False),
        sa.Column('target_drivers', sa.Integer(), nullable=False),
        sa.Column('target_riders', sa.Integer(), nullable=False),
        sa.Column('achieved_drivers', sa.Integer(), nullable=False, default=0),
        sa.Column('achieved_riders', sa.Integer(), nullable=False, default=0),
        sa.Column('drivers_active_count', sa.Integer(), nullable=False, default=0),
        sa.Column('riders_active_count', sa.Integer(), nullable=False, default=0),
        sa.Column('total_revenue_generated', sa.Numeric(12, 2), nullable=False, default=0),
        sa.Column('commission_earned', sa.Numeric(12, 2), nullable=False, default=0),
        sa.Column('status', sa.String(32), nullable=False, default='IN_PROGRESS'),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('completed_at', sa.TIMESTAMP(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['rep_id'], ['field_marketing_reps.rep_id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_field_targets_rep_id', 'field_rep_weekly_targets', ['rep_id'])
    op.create_index('idx_field_targets_week', 'field_rep_weekly_targets', ['week_start_date', 'week_end_date'])
    op.create_index('idx_field_targets_status', 'field_rep_weekly_targets', ['status'])
    
    # Referrals tracking table
    op.create_table(
        'field_rep_referrals',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('rep_id', sa.String(128), nullable=False),
        sa.Column('user_id', sa.String(128), nullable=False),
        sa.Column('user_type', sa.String(32), nullable=False),  # DRIVER or RIDER
        sa.Column('user_status', sa.String(32), nullable=False, default='REGISTERED'),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=False),
        sa.Column('total_rides', sa.Integer(), nullable=False, default=0),
        sa.Column('total_revenue', sa.Numeric(12, 2), nullable=False, default=0),
        sa.Column('last_active_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('referred_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('activated_at', sa.TIMESTAMP(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['rep_id'], ['field_marketing_reps.rep_id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_field_referrals_rep_id', 'field_rep_referrals', ['rep_id'])
    op.create_index('idx_field_referrals_user_id', 'field_rep_referrals', ['user_id'])
    op.create_index('idx_field_referrals_user_type', 'field_rep_referrals', ['user_type'])
    op.create_index('idx_field_referrals_active', 'field_rep_referrals', ['is_active'])
    
    # Unique constraint: one referral per user
    op.create_index('idx_field_referrals_unique_user', 'field_rep_referrals', ['user_id'], unique=True)
    
    # Performance reports table
    op.create_table(
        'field_rep_performance_reports',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('rep_id', sa.String(128), nullable=False),
        sa.Column('report_period_start', sa.Date(), nullable=False),
        sa.Column('report_period_end', sa.Date(), nullable=False),
        sa.Column('total_referrals', sa.Integer(), nullable=False, default=0),
        sa.Column('active_referrals', sa.Integer(), nullable=False, default=0),
        sa.Column('inactive_referrals', sa.Integer(), nullable=False, default=0),
        sa.Column('total_revenue_generated', sa.Numeric(12, 2), nullable=False, default=0),
        sa.Column('total_commission_earned', sa.Numeric(12, 2), nullable=False, default=0),
        sa.Column('targets_met_count', sa.Integer(), nullable=False, default=0),
        sa.Column('targets_missed_count', sa.Integer(), nullable=False, default=0),
        sa.Column('performance_score', sa.Numeric(5, 2), nullable=False, default=0),
        sa.Column('recommendation', sa.String(32), nullable=False),  # CONTINUE, WARNING, TERMINATE
        sa.Column('termination_recommended', sa.Boolean(), nullable=False, default=False),
        sa.Column('termination_reason', sa.Text(), nullable=True),
        sa.Column('generated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['rep_id'], ['field_marketing_reps.rep_id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_field_perf_rep_id', 'field_rep_performance_reports', ['rep_id'])
    op.create_index('idx_field_perf_generated', 'field_rep_performance_reports', ['generated_at'])
    
    # Trouble tickets table
    op.create_table(
        'field_rep_trouble_tickets',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('ticket_id', sa.String(128), nullable=False, unique=True),
        sa.Column('rep_id', sa.String(128), nullable=False),
        sa.Column('user_id', sa.String(128), nullable=False),
        sa.Column('user_type', sa.String(32), nullable=False),
        sa.Column('issue_category', sa.String(64), nullable=False),
        sa.Column('issue_description', sa.Text(), nullable=False),
        sa.Column('priority', sa.String(32), nullable=False, default='MEDIUM'),
        sa.Column('status', sa.String(32), nullable=False, default='OPEN'),
        sa.Column('assigned_to_cto', sa.Boolean(), nullable=False, default=False),
        sa.Column('cto_resolution', sa.Text(), nullable=True),
        sa.Column('resolved_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['rep_id'], ['field_marketing_reps.rep_id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_field_tickets_rep_id', 'field_rep_trouble_tickets', ['rep_id'])
    op.create_index('idx_field_tickets_status', 'field_rep_trouble_tickets', ['status'])
    op.create_index('idx_field_tickets_priority', 'field_rep_trouble_tickets', ['priority'])


def downgrade() -> None:
    op.drop_table('field_rep_trouble_tickets')
    op.drop_table('field_rep_performance_reports')
    op.drop_table('field_rep_referrals')
    op.drop_table('field_rep_weekly_targets')
    op.drop_table('field_marketing_reps')

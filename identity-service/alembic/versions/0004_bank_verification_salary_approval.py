"""Add bank verification and salary approval system

Revision ID: 0004
Revises: 0003
Create Date: 2026-01-16 09:10:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0004'
down_revision = '0003c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add bank account verification columns to field_marketing_reps
    op.add_column('field_marketing_reps', sa.Column('bank_account_number', sa.String(32), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('bank_ifsc_code', sa.String(16), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('bank_account_holder_name', sa.String(255), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('bank_verified', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('field_marketing_reps', sa.Column('bank_verification_status', sa.String(32), nullable=False, server_default='PENDING'))
    op.add_column('field_marketing_reps', sa.Column('bank_test_credit_txn_id', sa.String(128), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('bank_test_debit_txn_id', sa.String(128), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('bank_verified_at', sa.TIMESTAMP(), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('bank_verification_attempts', sa.Integer(), nullable=False, server_default='0'))
    
    # Add monthly salary columns
    op.add_column('field_marketing_reps', sa.Column('monthly_salary_inr', sa.Numeric(12, 2), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('salary_approved_by_chairman', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('field_marketing_reps', sa.Column('salary_approved_by_admin_id', sa.String(128), nullable=True))
    op.add_column('field_marketing_reps', sa.Column('salary_approved_at', sa.TIMESTAMP(), nullable=True))
    
    # Bank verification table for drivers
    op.create_table(
        'driver_bank_accounts',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('driver_id', sa.String(128), nullable=False, unique=True),
        sa.Column('bank_account_number', sa.String(32), nullable=False),
        sa.Column('bank_ifsc_code', sa.String(16), nullable=False),
        sa.Column('bank_account_holder_name', sa.String(255), nullable=False),
        sa.Column('bank_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('bank_verification_status', sa.String(32), nullable=False, default='PENDING'),
        sa.Column('bank_test_credit_txn_id', sa.String(128), nullable=True),
        sa.Column('bank_test_debit_txn_id', sa.String(128), nullable=True),
        sa.Column('bank_verified_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('bank_verification_attempts', sa.Integer(), nullable=False, default=0),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_driver_bank_driver_id', 'driver_bank_accounts', ['driver_id'])
    op.create_index('idx_driver_bank_verified', 'driver_bank_accounts', ['bank_verified'])
    
    # Monthly salary approval table
    op.create_table(
        'field_rep_salary_approvals',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('rep_id', sa.String(128), nullable=False),
        sa.Column('month', sa.Date(), nullable=False),
        sa.Column('base_salary', sa.Numeric(12, 2), nullable=False),
        sa.Column('commission', sa.Numeric(12, 2), nullable=False, default=0),
        sa.Column('total_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('approval_status', sa.String(32), nullable=False, default='PENDING'),
        sa.Column('approved_by_admin_id', sa.String(128), nullable=True),
        sa.Column('approved_by_admin_level', sa.Integer(), nullable=True),
        sa.Column('approved_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.Column('payment_status', sa.String(32), nullable=False, default='PENDING'),
        sa.Column('payment_txn_id', sa.String(128), nullable=True),
        sa.Column('paid_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['rep_id'], ['field_marketing_reps.rep_id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_salary_approval_rep_id', 'field_rep_salary_approvals', ['rep_id'])
    op.create_index('idx_salary_approval_month', 'field_rep_salary_approvals', ['month'])
    op.create_index('idx_salary_approval_status', 'field_rep_salary_approvals', ['approval_status'])
    op.create_index('idx_salary_approval_payment', 'field_rep_salary_approvals', ['payment_status'])
    
    # Unique constraint: one approval per rep per month
    op.create_index('idx_salary_approval_unique', 'field_rep_salary_approvals', ['rep_id', 'month'], unique=True)
    
    # Performance evaluation tracking (2-month window)
    op.create_table(
        'field_rep_performance_tracking',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('rep_id', sa.String(128), nullable=False),
        sa.Column('evaluation_period_start', sa.Date(), nullable=False),
        sa.Column('evaluation_period_end', sa.Date(), nullable=False),
        sa.Column('total_targets', sa.Integer(), nullable=False, default=0),
        sa.Column('targets_achieved', sa.Integer(), nullable=False, default=0),
        sa.Column('achievement_percentage', sa.Numeric(5, 2), nullable=False, default=0),
        sa.Column('below_threshold', sa.Boolean(), nullable=False, default=False),
        sa.Column('threshold_percentage', sa.Numeric(5, 2), nullable=False, default=80.00),
        sa.Column('consecutive_failures', sa.Integer(), nullable=False, default=0),
        sa.Column('termination_flagged', sa.Boolean(), nullable=False, default=False),
        sa.Column('termination_reason', sa.Text(), nullable=True),
        sa.Column('external_factors_noted', sa.Text(), nullable=True),
        sa.Column('weather_impact', sa.Boolean(), nullable=False, default=False),
        sa.Column('social_impact', sa.Boolean(), nullable=False, default=False),
        sa.Column('political_impact', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['rep_id'], ['field_marketing_reps.rep_id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_perf_tracking_rep_id', 'field_rep_performance_tracking', ['rep_id'])
    op.create_index('idx_perf_tracking_flagged', 'field_rep_performance_tracking', ['termination_flagged'])
    op.create_index('idx_perf_tracking_period', 'field_rep_performance_tracking', ['evaluation_period_start', 'evaluation_period_end'])


def downgrade() -> None:
    op.drop_table('field_rep_performance_tracking')
    op.drop_table('field_rep_salary_approvals')
    op.drop_table('driver_bank_accounts')
    
    op.drop_column('field_marketing_reps', 'salary_approved_at')
    op.drop_column('field_marketing_reps', 'salary_approved_by_admin_id')
    op.drop_column('field_marketing_reps', 'salary_approved_by_chairman')
    op.drop_column('field_marketing_reps', 'monthly_salary_inr')
    op.drop_column('field_marketing_reps', 'bank_verification_attempts')
    op.drop_column('field_marketing_reps', 'bank_verified_at')
    op.drop_column('field_marketing_reps', 'bank_test_debit_txn_id')
    op.drop_column('field_marketing_reps', 'bank_test_credit_txn_id')
    op.drop_column('field_marketing_reps', 'bank_verification_status')
    op.drop_column('field_marketing_reps', 'bank_verified')
    op.drop_column('field_marketing_reps', 'bank_account_holder_name')
    op.drop_column('field_marketing_reps', 'bank_ifsc_code')
    op.drop_column('field_marketing_reps', 'bank_account_number')

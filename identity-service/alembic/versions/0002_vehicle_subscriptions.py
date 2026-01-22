"""Add vehicle subscriptions and multi-vehicle support

Revision ID: 0002
Revises: 0001
Create Date: 2026-01-16 08:30:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0002c'
down_revision = '0002b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create driver_vehicles table - one driver can have many vehicles
    op.create_table(
        'driver_vehicles',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('driver_id', sa.String(128), nullable=False),
        sa.Column('vehicle_id', sa.String(128), nullable=False, unique=True),
        sa.Column('plate_number', sa.String(32), nullable=False, unique=True),
        sa.Column('vehicle_type', sa.String(64), nullable=False),
        sa.Column('manufacture_year', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('verified_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_driver_vehicles_driver_id', 'driver_vehicles', ['driver_id'])
    op.create_index('idx_driver_vehicles_active', 'driver_vehicles', ['driver_id', 'is_active'])
    
    # Create vehicle_subscriptions table - each vehicle has independent subscription
    op.create_table(
        'vehicle_subscriptions',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('vehicle_id', sa.String(128), nullable=False),
        sa.Column('driver_id', sa.String(128), nullable=False),
        sa.Column('subscription_tier', sa.String(32), nullable=False, default='FREE'),
        sa.Column('status', sa.String(32), nullable=False, default='ACTIVE'),
        sa.Column('billing_cycle', sa.String(32), nullable=False, default='MONTHLY'),
        sa.Column('amount_inr', sa.Numeric(12, 2), nullable=False, default=0),
        sa.Column('auto_renew', sa.Boolean(), nullable=False, default=True),
        sa.Column('started_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('expires_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('cancelled_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('cancellation_reason', sa.String(256), nullable=True),
        sa.Column('last_payment_id', sa.String(128), nullable=True),
        sa.Column('last_payment_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('next_billing_date', sa.TIMESTAMP(), nullable=True),
        sa.Column('notification_sent_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_vehicle_subs_vehicle_id', 'vehicle_subscriptions', ['vehicle_id'])
    op.create_index('idx_vehicle_subs_driver_id', 'vehicle_subscriptions', ['driver_id'])
    op.create_index('idx_vehicle_subs_expires', 'vehicle_subscriptions', ['expires_at'])
    op.create_index('idx_vehicle_subs_status', 'vehicle_subscriptions', ['status'])
    op.create_index('idx_vehicle_subs_auto_renew', 'vehicle_subscriptions', ['auto_renew', 'expires_at'])
    
    # Create subscription_notifications table for expiration warnings
    op.create_table(
        'subscription_notifications',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('subscription_id', sa.BigInteger(), nullable=False),
        sa.Column('vehicle_id', sa.String(128), nullable=False),
        sa.Column('driver_id', sa.String(128), nullable=False),
        sa.Column('notification_type', sa.String(64), nullable=False),
        sa.Column('days_until_expiry', sa.Integer(), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('sent_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('acknowledged_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['subscription_id'], ['vehicle_subscriptions.id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_sub_notif_driver_id', 'subscription_notifications', ['driver_id'])
    op.create_index('idx_sub_notif_sent_at', 'subscription_notifications', ['sent_at'])
    
    # Create subscription_payment_history table
    op.create_table(
        'subscription_payment_history',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('subscription_id', sa.BigInteger(), nullable=False),
        sa.Column('vehicle_id', sa.String(128), nullable=False),
        sa.Column('driver_id', sa.String(128), nullable=False),
        sa.Column('payment_id', sa.String(128), nullable=False),
        sa.Column('amount_inr', sa.Numeric(12, 2), nullable=False),
        sa.Column('payment_method', sa.String(64), nullable=True),
        sa.Column('status', sa.String(32), nullable=False),
        sa.Column('billing_period_start', sa.TIMESTAMP(), nullable=False),
        sa.Column('billing_period_end', sa.TIMESTAMP(), nullable=False),
        sa.Column('paid_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['subscription_id'], ['vehicle_subscriptions.id'], ondelete='CASCADE')
    )
    
    op.create_index('idx_sub_payment_driver_id', 'subscription_payment_history', ['driver_id'])
    op.create_index('idx_sub_payment_paid_at', 'subscription_payment_history', ['paid_at'])
    
    # Add constraint: only one active subscription per vehicle
    op.create_index(
        'idx_vehicle_subs_unique_active',
        'vehicle_subscriptions',
        ['vehicle_id'],
        unique=True,
        postgresql_where=sa.text("status = 'ACTIVE'")
    )


def downgrade() -> None:
    op.drop_table('subscription_payment_history')
    op.drop_table('subscription_notifications')
    op.drop_table('vehicle_subscriptions')
    op.drop_table('driver_vehicles')

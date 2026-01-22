"""
Database models for wallet service
"""
from sqlalchemy import (
    Column, String, DECIMAL, Integer, Boolean, DateTime,
    Text, CheckConstraint, Index, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal
import uuid

Base = declarative_base()


class Wallet(Base):
    __tablename__ = "wallets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    user_type = Column(String(20), nullable=False, index=True)
    
    balance = Column(DECIMAL(10, 2), nullable=False, default=0)
    blocked_amount = Column(DECIMAL(10, 2), nullable=False, default=0)
    
    wallet_limit = Column(DECIMAL(10, 2), nullable=False, default=100000)
    daily_load_limit = Column(DECIMAL(10, 2), default=200000)
    
    lifetime_loaded = Column(DECIMAL(12, 2), default=0)
    lifetime_spent = Column(DECIMAL(12, 2), default=0)
    lifetime_earned = Column(DECIMAL(12, 2), default=0)
    lifetime_redeemed = Column(DECIMAL(12, 2), default=0)
    total_commission_paid = Column(DECIMAL(12, 2), default=0)
    total_gst_paid = Column(DECIMAL(12, 2), default=0)
    
    kyc_level = Column(String(20), default='BASIC')
    kyc_verified_at = Column(DateTime)
    bank_account_verified = Column(Boolean, default=False)
    
    locked = Column(Boolean, default=False)
    locked_reason = Column(Text)
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    last_transaction_at = Column(DateTime)


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    wallet_id = Column(UUID(as_uuid=True), ForeignKey('wallets.id'), nullable=False, index=True)
    
    type = Column(String(30), nullable=False, index=True)
    amount = Column(DECIMAL(10, 2), nullable=False)
    
    balance_before = Column(DECIMAL(10, 2), nullable=False)
    balance_after = Column(DECIMAL(10, 2), nullable=False)
    
    ride_id = Column(UUID(as_uuid=True))
    ride_request_id = Column(UUID(as_uuid=True))
    payment_gateway_txn_id = Column(String(100))
    bank_reference = Column(String(100))
    
    status = Column(String(20), nullable=False, default='PENDING', index=True)
    description = Column(Text, nullable=False)
    metadata = Column(JSONB, default={})
    
    created_at = Column(DateTime, server_default=func.now(), index=True)
    processed_at = Column(DateTime)


class UserLifetimeEarnings(Base):
    """
    Track lifetime revenue generated from each user (customer and driver)
    Used for financial analytics and targeted offers
    """
    __tablename__ = "user_lifetime_earnings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    user_type = Column(String(20), nullable=False, index=True)
    
    total_revenue_generated = Column(DECIMAL(12, 2), default=0)
    total_commission_earned = Column(DECIMAL(12, 2), default=0)
    total_rides = Column(Integer, default=0)
    
    avg_ride_value = Column(DECIMAL(10, 2), default=0)
    lifetime_value_score = Column(DECIMAL(5, 2), default=0)
    
    first_transaction_at = Column(DateTime)
    last_transaction_at = Column(DateTime)
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_user_lifetime_user', 'user_id'),
    )


class PromoOffer(Base):
    """
    Promotional offers with ride requirements and cashback
    Examples:
    - 5% cashback for 3 rides in 5 days
    - 4% cashback for next 5 consecutive rides
    """
    __tablename__ = "promo_offers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(50), unique=True, nullable=False, index=True)
    
    title = Column(String(200), nullable=False)
    description = Column(Text)
    
    offer_type = Column(String(30), nullable=False, index=True)
    cashback_percentage = Column(DECIMAL(5, 2), nullable=False)
    flat_cashback_amount = Column(DECIMAL(10, 2), default=0)
    
    min_ride_value = Column(DECIMAL(10, 2), default=0)
    max_cashback_per_ride = Column(DECIMAL(10, 2), default=1000)
    
    required_rides_count = Column(Integer, default=1)
    required_consecutive = Column(Boolean, default=False)
    completion_days = Column(Integer, nullable=True)
    
    total_offer_cap = Column(DECIMAL(12, 2), default=200000)
    total_redeemed = Column(DECIMAL(12, 2), default=0)
    
    user_usage_limit = Column(Integer, default=1)
    
    valid_from = Column(DateTime, nullable=False)
    valid_until = Column(DateTime, nullable=False)
    
    is_active = Column(Boolean, default=True, index=True)
    is_expired = Column(Boolean, default=False, index=True)
    
    target_user_type = Column(String(20), default='CUSTOMER')
    target_cities = Column(JSONB, default=list)
    
    metadata = Column(JSONB, default={})
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        CheckConstraint('cashback_percentage >= 0 AND cashback_percentage <= 100', name='check_valid_percentage'),
        CheckConstraint('total_redeemed <= total_offer_cap', name='check_offer_cap'),
        Index('idx_promo_code', 'code'),
        Index('idx_promo_active', 'is_active', 'is_expired'),
    )


class UserPromoUsage(Base):
    """
    Track promo code usage per user with ride progress
    """
    __tablename__ = "user_promo_usage"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    promo_id = Column(UUID(as_uuid=True), ForeignKey('promo_offers.id'), nullable=False, index=True)
    
    activated_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime, nullable=True)
    
    rides_completed = Column(Integer, default=0)
    rides_required = Column(Integer, nullable=False)
    
    consecutive_streak = Column(Integer, default=0)
    last_ride_at = Column(DateTime)
    
    total_cashback_earned = Column(DECIMAL(10, 2), default=0)
    
    status = Column(String(20), nullable=False, default='ACTIVE', index=True)
    
    completed_at = Column(DateTime)
    expired_at = Column(DateTime)
    
    ride_ids = Column(JSONB, default=list)
    
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        Index('idx_user_promo_user', 'user_id', 'promo_id'),
        Index('idx_user_promo_status', 'status'),
    )


class CashbackTransaction(Base):
    """
    Cashback credited to wallet from promo offers
    """
    __tablename__ = "cashback_transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    promo_id = Column(UUID(as_uuid=True), ForeignKey('promo_offers.id'), nullable=False)
    user_promo_usage_id = Column(UUID(as_uuid=True), ForeignKey('user_promo_usage.id'), nullable=False)
    
    ride_id = Column(UUID(as_uuid=True), nullable=False)
    
    ride_fare = Column(DECIMAL(10, 2), nullable=False)
    cashback_percentage = Column(DECIMAL(5, 2), nullable=False)
    cashback_amount = Column(DECIMAL(10, 2), nullable=False)
    
    wallet_transaction_id = Column(UUID(as_uuid=True))
    
    status = Column(String(20), default='PENDING', index=True)
    
    created_at = Column(DateTime, server_default=func.now(), index=True)
    credited_at = Column(DateTime)
    
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        Index('idx_cashback_user', 'user_id'),
        Index('idx_cashback_promo', 'promo_id'),
    )

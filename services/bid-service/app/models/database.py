"""
Database models for bid service
SQLAlchemy ORM models
"""
from sqlalchemy import (
    Column, String, DECIMAL, Integer, Boolean, DateTime,
    Text, CheckConstraint, Index, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from geoalchemy2 import Geography
import uuid
from datetime import datetime
from sqlalchemy import Numeric

Base = declarative_base()


class RideRequest(Base):
    __tablename__ = "ride_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Location
    pickup_location = Column(Geography(geometry_type='POINT', srid=4326), nullable=False)
    pickup_address = Column(Text, nullable=False)
    drop_location = Column(Geography(geometry_type='POINT', srid=4326), nullable=False)
    drop_address = Column(Text, nullable=False)
    
    # Trip Details
    estimated_distance_km = Column(DECIMAL(10, 2))
    estimated_duration_min = Column(Integer)
    vehicle_type = Column(String(50), nullable=False)
    
    # Pricing
    estimated_base_fare = Column(DECIMAL(10, 2))
    max_budget = Column(DECIMAL(10, 2))
    surge_multiplier = Column(DECIMAL(3, 2), default=1.0)
    
    # Bid Management
    bid_deadline = Column(DateTime, nullable=False, index=True)
    auto_select_enabled = Column(Boolean, default=True)
    min_bids_required = Column(Integer, default=1)
    
    # Status
    status = Column(String(30), nullable=False, default='BIDDING_OPEN', index=True)
    
    # Winner
    winning_bid_id = Column(UUID(as_uuid=True))
    matched_driver_id = Column(UUID(as_uuid=True))
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    bidding_closed_at = Column(DateTime)
    matched_at = Column(DateTime)
    ride_started_at = Column(DateTime)
    ride_completed_at = Column(DateTime)
    
    # Compliance
    state_code = Column(String(10), index=True)
    compliance_validated = Column(Boolean, default=False)
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        CheckConstraint('surge_multiplier <= 1.5', name='check_surge_cap'),
        Index('idx_bidding_open', 'bid_deadline', postgresql_where=(Column('status') == 'BIDDING_OPEN')),
    )


class Bid(Base):
    __tablename__ = "bids"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ride_request_id = Column(UUID(as_uuid=True), ForeignKey('ride_requests.id', ondelete='CASCADE'), nullable=False, index=True)
    driver_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Bid Details
    bid_amount = Column(DECIMAL(10, 2), nullable=False)
    estimated_pickup_time = Column(Integer, nullable=False)
    
    # Driver Info (denormalized)
    driver_rating = Column(DECIMAL(3, 2), nullable=False)
    driver_total_rides = Column(Integer, nullable=False)
    driver_name = Column(String(100))
    driver_phone = Column(String(20))
    driver_photo_url = Column(Text)
    vehicle_number = Column(String(20))
    vehicle_model = Column(String(100))
    
    # Pricing Breakdown
    base_fare = Column(DECIMAL(10, 2), nullable=False)
    distance_charge = Column(DECIMAL(10, 2))
    time_charge = Column(DECIMAL(10, 2))
    surge_charge = Column(DECIMAL(10, 2), default=0)
    
    # Commission Calculation
    commission_rate = Column(DECIMAL(5, 4), nullable=False)
    commission_amount = Column(DECIMAL(10, 2), nullable=False)
    gst_on_commission = Column(DECIMAL(10, 2), nullable=False)
    driver_net_earnings = Column(DECIMAL(10, 2), nullable=False)
    
    # Ranking
    ai_score = Column(DECIMAL(5, 2))
    rank = Column(Integer)
    
    # Status
    status = Column(String(20), nullable=False, default='PENDING', index=True)
    
    # Timestamps
    submitted_at = Column(DateTime, server_default=func.now(), index=True)
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime)
    
    # Compliance
    complies_with_min_fare = Column(Boolean, default=True)
    complies_with_max_surge = Column(Boolean, default=True)
    complies_with_commission = Column(Boolean, default=True)
    
    # Optional message
    message = Column(String(200))
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        CheckConstraint('bid_amount > 0', name='check_positive_bid'),
        CheckConstraint('commission_rate <= 0.20', name='check_commission_cap'),
        Index('idx_ride_bid_rank', 'ride_request_id', 'rank'),
    )


class Ride(Base):
    __tablename__ = "rides"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ride_request_id = Column(UUID(as_uuid=True), ForeignKey('ride_requests.id'), nullable=False)
    bid_id = Column(UUID(as_uuid=True), ForeignKey('bids.id'), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    driver_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Route
    pickup_location = Column(Geography(geometry_type='POINT', srid=4326), nullable=False)
    pickup_address = Column(Text, nullable=False)
    drop_location = Column(Geography(geometry_type='POINT', srid=4326), nullable=False)
    drop_address = Column(Text, nullable=False)
    actual_route = Column(Geography(geometry_type='LINESTRING', srid=4326))
    
    # Trip Metrics
    actual_distance_km = Column(DECIMAL(10, 2))
    actual_duration_min = Column(Integer)
    waiting_time_min = Column(Integer, default=0)
    
    # Pricing
    bid_amount = Column(DECIMAL(10, 2), nullable=False)
    waiting_charges = Column(DECIMAL(10, 2), default=0)
    toll_charges = Column(DECIMAL(10, 2), default=0)
    parking_charges = Column(DECIMAL(10, 2), default=0)
    final_fare = Column(DECIMAL(10, 2), nullable=False)
    
    # Commission & Taxes
    commission_rate = Column(DECIMAL(5, 4), nullable=False)
    commission_amount = Column(DECIMAL(10, 2), nullable=False)
    cgst = Column(DECIMAL(10, 2), default=0)
    sgst = Column(DECIMAL(10, 2), default=0)
    igst = Column(DECIMAL(10, 2), default=0)
    total_gst = Column(DECIMAL(10, 2), nullable=False)
    
    # Earnings
    driver_gross_earnings = Column(DECIMAL(10, 2), nullable=False)
    driver_net_earnings = Column(DECIMAL(10, 2), nullable=False)
    platform_earnings = Column(DECIMAL(10, 2), nullable=False)
    
    # Payment
    payment_status = Column(String(20), default='PENDING', index=True)
    wallet_transaction_id = Column(UUID(as_uuid=True))
    
    # Ratings
    customer_rating = Column(Integer)
    driver_rating = Column(Integer)
    customer_feedback = Column(Text)
    driver_feedback = Column(Text)
    
    # Status
    status = Column(String(30), nullable=False)
    
    # Timestamps
    started_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=False, index=True)
    
    # Compliance
    complies_with_surge_cap = Column(Boolean, default=True)
    complies_with_commission_cap = Column(Boolean, default=True)
    gst_invoice_generated = Column(Boolean, default=False)
    gst_invoice_number = Column(String(50))
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        CheckConstraint('customer_rating >= 1 AND customer_rating <= 5', name='check_customer_rating'),
        CheckConstraint('driver_rating >= 1 AND driver_rating <= 5', name='check_driver_rating'),
    )


class Wallet(Base):
    __tablename__ = "wallets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    user_type = Column(String(20), nullable=False, index=True)
    
    # Balance
    balance = Column(DECIMAL(10, 2), nullable=False, default=0)
    blocked_amount = Column(DECIMAL(10, 2), nullable=False, default=0)
    
    # Limits
    wallet_limit = Column(DECIMAL(10, 2), nullable=False, default=10000)
    daily_load_limit = Column(DECIMAL(10, 2), default=200000)
    transaction_limit = Column(DECIMAL(10, 2), default=100000)
    
    # Lifetime Stats
    lifetime_loaded = Column(DECIMAL(12, 2), default=0)
    lifetime_spent = Column(DECIMAL(12, 2), default=0)
    lifetime_earned = Column(DECIMAL(12, 2), default=0)
    lifetime_redeemed = Column(DECIMAL(12, 2), default=0)
    total_commission_paid = Column(DECIMAL(12, 2), default=0)
    total_gst_paid = Column(DECIMAL(12, 2), default=0)
    
    # Verification
    kyc_level = Column(String(20), default='BASIC')
    kyc_verified_at = Column(DateTime)
    pan_verified = Column(Boolean, default=False)
    bank_account_verified = Column(Boolean, default=False)
    
    # Security
    pin_set = Column(Boolean, default=False)
    pin_hash = Column(String(255))
    locked = Column(Boolean, default=False)
    locked_reason = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    last_transaction_at = Column(DateTime)
    
    __table_args__ = (
        CheckConstraint('balance >= 0', name='check_positive_balance'),
        CheckConstraint('blocked_amount >= 0', name='check_positive_blocked'),
    )


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    wallet_id = Column(UUID(as_uuid=True), ForeignKey('wallets.id'), nullable=False, index=True)
    
    # Transaction Details
    type = Column(String(30), nullable=False, index=True)
    amount = Column(DECIMAL(10, 2), nullable=False)
    
    # Balance Snapshots
    balance_before = Column(DECIMAL(10, 2), nullable=False)
    balance_after = Column(DECIMAL(10, 2), nullable=False)
    
    # References
    ride_id = Column(UUID(as_uuid=True))
    ride_request_id = Column(UUID(as_uuid=True))
    payment_gateway_txn_id = Column(String(100))
    bank_reference = Column(String(100))
    
    # Status
    status = Column(String(20), nullable=False, default='PENDING', index=True)
    
    # Description
    description = Column(Text, nullable=False)
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    processed_at = Column(DateTime)
    
    __table_args__ = (
        Index('idx_wallet_created', 'wallet_id', 'created_at'),
    )


class BidAuditLog(Base):
    __tablename__ = "bid_audit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    bid_id = Column(UUID(as_uuid=True), index=True)
    ride_request_id = Column(UUID(as_uuid=True), index=True)
    
    # Event
    event_type = Column(String(50), nullable=False, index=True)
    
    # Actor
    actor_id = Column(UUID(as_uuid=True))
    actor_type = Column(String(20))
    
    # Changes
    old_status = Column(String(20))
    new_status = Column(String(20))
    old_rank = Column(Integer)
    new_rank = Column(Integer)
    
    # Context
    reason = Column(Text)
    metadata = Column(JSONB, default={})
    
    # Timestamp
    timestamp = Column(DateTime, server_default=func.now(), index=True)
    
    __table_args__ = (
        Index('idx_bid_timestamp', 'bid_id', 'timestamp'),
        Index('idx_ride_timestamp', 'ride_request_id', 'timestamp'),
    )


class ComplianceRule(Base):
    __tablename__ = "compliance_rules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Jurisdiction
    country_code = Column(String(10), default='IN')
    state_code = Column(String(10), index=True)
    city = Column(String(100))
    
    # Rule Type
    rule_type = Column(String(50), nullable=False, index=True)
    
    # Rule Values (JSON)
    rule_value = Column(JSONB, nullable=False)
    
    # Validity
    effective_from = Column(DateTime, nullable=False)
    effective_to = Column(DateTime)
    is_active = Column(Boolean, default=True, index=True)
    
    # Priority
    priority = Column(Integer, default=100)
    
    # Metadata
    description = Column(Text)
    reference_law = Column(Text)
    created_by = Column(UUID(as_uuid=True))
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_active_rules', 'is_active', 'effective_from', 'effective_to'),
    )


class DriverInsurance(Base):
    __tablename__ = "driver_insurance"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    
    # Master Policy
    master_policy_id = Column(UUID(as_uuid=True))
    policy_number = Column(String(100), nullable=False)
    
    # Coverage
    health_insurance_amount = Column(DECIMAL(12, 2), nullable=False, default=500000)
    term_insurance_amount = Column(DECIMAL(12, 2), nullable=False, default=1000000)
    accident_coverage_amount = Column(DECIMAL(12, 2), default=1000000)
    
    # Validity
    coverage_start_date = Column(DateTime, nullable=False)
    coverage_end_date = Column(DateTime, nullable=False, index=True)
    is_active = Column(Boolean, default=True)
    
    # Claims
    claims_filed = Column(Integer, default=0)
    total_claims_amount = Column(DECIMAL(12, 2), default=0)
    
    # Verification
    verified_by_admin = Column(Boolean, default=False)
    verified_at = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_expiry', 'coverage_end_date', postgresql_where=(Column('is_active') == True)),
    )


class DriverWorkSession(Base):
    __tablename__ = "driver_work_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Session
    session_start = Column(DateTime, nullable=False)
    session_end = Column(DateTime)
    duration_hours = Column(DECIMAL(5, 2))
    
    # Rides Completed
    rides_completed = Column(Integer, default=0)
    earnings = Column(DECIMAL(10, 2), default=0)
    
    # Break Compliance
    previous_session_end = Column(DateTime)
    break_duration_hours = Column(DECIMAL(5, 2))
    complies_with_break_rule = Column(Boolean, default=True)
    
    # Compliance Validation
    complies_with_max_hours = Column(Boolean, default=True)
    auto_logged_out = Column(Boolean, default=False)
    logout_reason = Column(String(50))
    
    # Status
    status = Column(String(20), default='ACTIVE')
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    
    __table_args__ = (
        CheckConstraint('duration_hours <= 12', name='check_max_12_hours'),
        Index('idx_driver_session', 'driver_id', 'session_start'),
        Index('idx_active_session', 'driver_id', postgresql_where=(Column('status') == 'ACTIVE')),
    )

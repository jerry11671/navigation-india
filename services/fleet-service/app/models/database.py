"""
Database models for Fleet Service
Vehicle Management, Power of Attorney, Gold Premium Membership
"""
from sqlalchemy import (
    Column, String, DECIMAL, Integer, Boolean, DateTime,
    Text, CheckConstraint, Index, ForeignKey, Enum
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal
import uuid
import enum

Base = declarative_base()


class VehiclePhase(str, enum.Enum):
    """Vehicle rollout phases"""
    PHASE_1_URBAN = "PHASE_1_URBAN"
    PHASE_2_LOGISTICS = "PHASE_2_LOGISTICS"
    PHASE_3_HEAVY = "PHASE_3_HEAVY"
    PHASE_4_SPECIALIZED = "PHASE_4_SPECIALIZED"
    PHASE_5_PREMIUM = "PHASE_5_PREMIUM"


class VehicleCategory(str, enum.Enum):
    """Vehicle categories"""
    TWO_WHEELER = "TWO_WHEELER"
    THREE_WHEELER = "THREE_WHEELER"
    FOUR_WHEELER_PASSENGER = "FOUR_WHEELER_PASSENGER"
    LIGHT_COMMERCIAL = "LIGHT_COMMERCIAL"
    MEDIUM_COMMERCIAL = "MEDIUM_COMMERCIAL"
    HEAVY_COMMERCIAL = "HEAVY_COMMERCIAL"
    SPECIALIZED = "SPECIALIZED"
    LUXURY = "LUXURY"
    EMERGENCY = "EMERGENCY"


class VehicleType(Base):
    """
    47 Vehicle types across 5 phases
    Configurable per phase rollout
    """
    __tablename__ = "vehicle_types"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    
    phase = Column(String(30), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    
    # Specifications
    capacity_passengers = Column(Integer, default=0)
    capacity_cargo_kg = Column(Integer, default=0)
    
    # Pricing
    base_fare = Column(DECIMAL(10, 2), nullable=False)
    per_km_rate = Column(DECIMAL(10, 2), nullable=False)
    per_minute_rate = Column(DECIMAL(10, 2), default=0)
    
    # Features
    features = Column(JSONB, default=list)
    requirements = Column(JSONB, default=list)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    available_from = Column(DateTime, nullable=True)
    
    # Metadata
    description = Column(Text)
    icon_url = Column(String(255))
    metadata = Column(JSONB, default={})
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_vehicle_type_phase_active', 'phase', 'is_active'),
        Index('idx_vehicle_type_category', 'category'),
    )


class MembershipTier(str, enum.Enum):
    """Membership tiers"""
    BASIC = "BASIC"
    SILVER = "SILVER"
    GOLD_PREMIUM = "GOLD_PREMIUM"


class GoldPremiumMembership(Base):
    """
    Gold Premium Membership for multi-vehicle owners
    - ₹250 per vehicle for 6 months
    - ₹2,500 per vehicle for same-day expedite approval
    - ₹25 per vehicle for renewal
    - 15-day auto-approval if not expedited
    - Only for owners with 2+ vehicles
    """
    __tablename__ = "gold_premium_memberships"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    
    # Pricing (dynamically configurable from admin)
    price_per_vehicle = Column(DECIMAL(10, 2), default=250.00)
    expedite_fee_per_vehicle = Column(DECIMAL(10, 2), default=2500.00)
    renewal_fee_per_vehicle = Column(DECIMAL(10, 2), default=25.00)
    
    # Vehicle count
    total_vehicles_registered = Column(Integer, default=0)
    vehicles_in_current_application = Column(Integer, default=0)
    
    # Membership period
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)
    membership_duration_months = Column(Integer, default=6)
    
    # Status
    status = Column(String(30), nullable=False, default='PENDING', index=True)
    # PENDING_PAYMENT, PENDING_APPROVAL, ACTIVE, EXPIRED, RENEWED
    
    # Application tracking
    application_submitted_at = Column(DateTime, server_default=func.now())
    is_expedited = Column(Boolean, default=False)
    expedite_paid_at = Column(DateTime)
    
    # Auto-approval (15 days)
    auto_approve_date = Column(DateTime, nullable=True)
    approved_at = Column(DateTime)
    approved_by_admin_id = Column(UUID(as_uuid=True))
    
    # Payment tracking
    total_amount_paid = Column(DECIMAL(12, 2), default=0)
    payment_transaction_id = Column(UUID(as_uuid=True))
    
    # Commission configuration
    daily_commission_on_owner_earnings = Column(DECIMAL(5, 4), default=0.0000)
    # Charged only to owner, not delegated drivers
    
    # Renewal tracking
    renewal_count = Column(Integer, default=0)
    last_renewed_at = Column(DateTime)
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_gold_member_owner', 'owner_id'),
        Index('idx_gold_member_status', 'status'),
        Index('idx_gold_auto_approve', 'auto_approve_date', postgresql_where=(Column('status') == 'PENDING_APPROVAL')),
    )


class Vehicle(Base):
    """
    Vehicle registration
    Owners can have multiple vehicles (requires Gold Premium for 2+)
    """
    __tablename__ = "vehicles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Vehicle details
    vehicle_type_id = Column(UUID(as_uuid=True), ForeignKey('vehicle_types.id'), nullable=False)
    registration_number = Column(String(20), unique=True, nullable=False, index=True)
    
    manufacturer = Column(String(100))
    model = Column(String(100))
    year = Column(Integer)
    color = Column(String(50))
    
    # Documents
    rc_book_number = Column(String(50))
    rc_book_verified = Column(Boolean, default=False)
    insurance_policy_number = Column(String(50))
    insurance_expiry = Column(DateTime)
    insurance_verified = Column(Boolean, default=False)
    fitness_certificate_number = Column(String(50))
    fitness_expiry = Column(DateTime)
    
    # Status
    status = Column(String(30), default='PENDING_VERIFICATION', index=True)
    # PENDING_VERIFICATION, ACTIVE, INACTIVE, SUSPENDED, DELEGATED
    
    is_available_for_rides = Column(Boolean, default=False)
    currently_delegated = Column(Boolean, default=False, index=True)
    current_delegate_driver_id = Column(UUID(as_uuid=True), nullable=True)
    
    # Verification
    verified_at = Column(DateTime)
    verified_by_admin_id = Column(UUID(as_uuid=True))
    
    # Metadata
    features = Column(JSONB, default=list)
    metadata = Column(JSONB, default={})
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_vehicle_owner', 'owner_id'),
        Index('idx_vehicle_status', 'status'),
        Index('idx_vehicle_delegated', 'currently_delegated', 'current_delegate_driver_id'),
    )


class PowerOfAttorney(Base):
    """
    Power of Attorney for vehicle delegation
    Owner delegates vehicle to verified driver with time window
    Requires BILATERAL confirmation:
    1. Owner proposes delegation
    2. Driver must accept
    
    Records retained for 7 years for legal compliance
    """
    __tablename__ = "power_of_attorney"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Parties
    owner_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    vehicle_id = Column(UUID(as_uuid=True), ForeignKey('vehicles.id'), nullable=False, index=True)
    delegate_driver_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Time window
    delegation_start = Column(DateTime, nullable=False, index=True)
    delegation_end = Column(DateTime, nullable=False, index=True)
    
    # Owner proposal
    proposed_by_owner_at = Column(DateTime, server_default=func.now())
    owner_confirmation_signature = Column(Text, nullable=False)
    owner_ip_address = Column(String(50))
    owner_device_info = Column(JSONB, default={})
    
    # Driver acceptance (BILATERAL CONFIRMATION)
    driver_acceptance_status = Column(String(30), default='PENDING', index=True)
    # PENDING, ACCEPTED, REJECTED, EXPIRED
    
    driver_accepted_at = Column(DateTime, nullable=True)
    driver_confirmation_signature = Column(Text, nullable=True)
    driver_ip_address = Column(String(50))
    driver_device_info = Column(JSONB, default={})
    driver_acceptance_terms_acknowledged = Column(Boolean, default=False)
    
    # Status
    status = Column(String(30), default='PROPOSED', index=True)
    # PROPOSED, ACTIVE, COMPLETED, CANCELLED, REJECTED, EXPIRED
    
    activated_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    cancelled_by = Column(String(20))  # OWNER, DRIVER, ADMIN, SYSTEM
    cancellation_reason = Column(Text)
    
    # Liability acknowledgment
    driver_liability_acknowledged = Column(Boolean, default=False)
    liability_terms = Column(Text, nullable=False)
    
    # Admin approval (if required)
    requires_admin_approval = Column(Boolean, default=False)
    admin_approved = Column(Boolean, default=False)
    admin_approved_by = Column(UUID(as_uuid=True))
    admin_approved_at = Column(DateTime)
    
    # Audit trail flags
    is_archived = Column(Boolean, default=False, index=True)
    archive_date = Column(DateTime, nullable=True)
    retention_until = Column(DateTime, nullable=False, index=True)
    # 7 years from creation
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    created_at = Column(DateTime, server_default=func.now(), index=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_poa_owner', 'owner_id'),
        Index('idx_poa_driver', 'delegate_driver_id'),
        Index('idx_poa_vehicle', 'vehicle_id'),
        Index('idx_poa_status', 'status'),
        Index('idx_poa_active_window', 'delegation_start', 'delegation_end', 
              postgresql_where=(Column('status') == 'ACTIVE')),
        Index('idx_poa_retention', 'retention_until', 'is_archived'),
        CheckConstraint('delegation_end > delegation_start', name='check_valid_delegation_period'),
    )


class VehicleDelegationAuditLog(Base):
    """
    7-year audit trail for all vehicle delegation events
    Immutable record of all actions
    """
    __tablename__ = "vehicle_delegation_audit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    poa_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Event details
    event_type = Column(String(50), nullable=False, index=True)
    # PROPOSED, DRIVER_VIEWED, DRIVER_ACCEPTED, DRIVER_REJECTED, ACTIVATED, 
    # RIDE_STARTED, RIDE_COMPLETED, CANCELLED, EXPIRED, ADMIN_ACTION
    
    actor_id = Column(UUID(as_uuid=True), nullable=False)
    actor_type = Column(String(20), nullable=False)  # OWNER, DRIVER, ADMIN, SYSTEM
    
    # Context
    event_data = Column(JSONB, nullable=False)
    ip_address = Column(String(50))
    user_agent = Column(Text)
    device_fingerprint = Column(String(255))
    
    # Location
    latitude = Column(DECIMAL(10, 8))
    longitude = Column(DECIMAL(11, 8))
    
    # Timestamp (immutable)
    timestamp = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # Retention
    retention_until = Column(DateTime, nullable=False, index=True)
    
    __table_args__ = (
        Index('idx_audit_poa', 'poa_id', 'timestamp'),
        Index('idx_audit_event', 'event_type', 'timestamp'),
        Index('idx_audit_actor', 'actor_id', 'timestamp'),
        Index('idx_audit_retention', 'retention_until'),
    )


class VehicleDelegationValidation(Base):
    """
    Real-time validation checks for delegation
    Prevents conflicts and ensures compliance
    """
    __tablename__ = "vehicle_delegation_validations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    poa_id = Column(UUID(as_uuid=True), ForeignKey('power_of_attorney.id'), nullable=False)
    
    # Validation checks
    owner_has_gold_membership = Column(Boolean, nullable=False)
    owner_membership_valid = Column(Boolean, nullable=False)
    
    vehicle_verified = Column(Boolean, nullable=False)
    vehicle_insurance_valid = Column(Boolean, nullable=False)
    vehicle_fitness_valid = Column(Boolean, nullable=False)
    
    driver_verified = Column(Boolean, nullable=False)
    driver_license_valid = Column(Boolean, nullable=False)
    driver_has_no_active_ride = Column(Boolean, nullable=False)
    driver_not_delegated_elsewhere = Column(Boolean, nullable=False)
    
    vehicle_not_booked = Column(Boolean, nullable=False)
    no_time_conflict = Column(Boolean, nullable=False)
    
    all_checks_passed = Column(Boolean, nullable=False, index=True)
    
    # Validation result
    validation_errors = Column(JSONB, default=list)
    validation_warnings = Column(JSONB, default=list)
    
    validated_at = Column(DateTime, server_default=func.now())
    
    __table_args__ = (
        Index('idx_validation_poa', 'poa_id'),
    )


class GoldMembershipPrivilege(Base):
    """
    Configurable privileges for Gold Premium members
    Admin can add/modify privileges
    """
    __tablename__ = "gold_membership_privileges"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    privilege_code = Column(String(50), unique=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    
    is_active = Column(Boolean, default=True)
    
    # Configuration
    config = Column(JSONB, default={})
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class GoldMembershipPricingConfig(Base):
    """
    Dynamic pricing configuration for Gold Premium membership
    Admin can update from admin panel
    """
    __tablename__ = "gold_membership_pricing_config"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Pricing
    base_price_per_vehicle = Column(DECIMAL(10, 2), default=250.00)
    expedite_fee_per_vehicle = Column(DECIMAL(10, 2), default=2500.00)
    renewal_fee_per_vehicle = Column(DECIMAL(10, 2), default=25.00)
    
    # Duration
    membership_duration_months = Column(Integer, default=6)
    
    # Approval timeline
    auto_approve_days = Column(Integer, default=15)
    
    # Commission
    default_owner_commission_rate = Column(DECIMAL(5, 4), default=0.0000)
    
    # Requirements
    min_vehicles_required = Column(Integer, default=2)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    effective_from = Column(DateTime, server_default=func.now())
    
    # Audit
    created_by_admin_id = Column(UUID(as_uuid=True))
    created_at = Column(DateTime, server_default=func.now())
    
    __table_args__ = (
        Index('idx_pricing_active', 'is_active', 'effective_from'),
    )

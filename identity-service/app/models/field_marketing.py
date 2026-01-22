"""Field Marketing Representatives models"""
from datetime import datetime, date
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    TIMESTAMP,
    Integer,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class RepStatus(str, Enum):
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    BACKGROUND_CHECK = "BACKGROUND_CHECK"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    TERMINATED = "TERMINATED"


class BackgroundCheckStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class TargetStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class UserType(str, Enum):
    DRIVER = "DRIVER"
    RIDER = "RIDER"


class TicketPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TicketStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class PerformanceRecommendation(str, Enum):
    CONTINUE = "CONTINUE"
    WARNING = "WARNING"
    TERMINATE = "TERMINATE"


class FieldMarketingRep(Base):
    __tablename__ = "field_marketing_reps"

    id = Column(BigInteger, primary_key=True)
    rep_id = Column(String(128), nullable=False, unique=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    phone = Column(String(20), nullable=False)
    full_name = Column(String(255), nullable=False)
    status = Column(String(32), nullable=False, default=RepStatus.PENDING_VERIFICATION.value, index=True)
    employment_type = Column(String(32), nullable=False, default="PART_TIME_CONTRACTOR")
    
    # DigiLocker verification
    digilocker_verified = Column(Boolean, nullable=False, default=False)
    digilocker_id = Column(String(128), nullable=True)
    aadhaar_verified = Column(Boolean, nullable=False, default=False)
    pan_verified = Column(Boolean, nullable=False, default=False)
    
    # Educational qualifications
    tenth_standard_verified = Column(Boolean, nullable=False, default=False)
    tenth_standard_doc_id = Column(String(128), nullable=True)
    twelfth_standard_verified = Column(Boolean, nullable=False, default=False)
    twelfth_standard_doc_id = Column(String(128), nullable=True)
    diploma_verified = Column(Boolean, nullable=False, default=False)
    diploma_doc_id = Column(String(128), nullable=True)
    degree_verified = Column(Boolean, nullable=False, default=False)
    degree_doc_id = Column(String(128), nullable=True)
    
    # Background check
    background_check_status = Column(String(32), nullable=False, default=BackgroundCheckStatus.PENDING.value)
    background_check_completed_at = Column(TIMESTAMP, nullable=True)
    background_check_notes = Column(Text, nullable=True)
    
    # Access control
    portal_access_enabled = Column(Boolean, nullable=False, default=False)
    first_login_at = Column(TIMESTAMP, nullable=True)
    last_login_at = Column(TIMESTAMP, nullable=True)
    
    # Referral code
    referral_code = Column(String(32), nullable=False, unique=True, index=True)
    
    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    terminated_at = Column(TIMESTAMP, nullable=True)
    termination_reason = Column(Text, nullable=True)
    
    # Relationships
    weekly_targets = relationship("FieldRepWeeklyTarget", back_populates="rep", cascade="all, delete-orphan")
    referrals = relationship("FieldRepReferral", back_populates="rep", cascade="all, delete-orphan")
    performance_reports = relationship("FieldRepPerformanceReport", back_populates="rep", cascade="all, delete-orphan")
    trouble_tickets = relationship("FieldRepTroubleTicket", back_populates="rep", cascade="all, delete-orphan")

    def is_verified(self) -> bool:
        """Check if rep has completed all verifications"""
        return (
            self.digilocker_verified
            and self.aadhaar_verified
            and self.tenth_standard_verified
            and self.twelfth_standard_verified
            and self.background_check_status == BackgroundCheckStatus.APPROVED.value
        )

    def can_access_portal(self) -> bool:
        """Check if rep can access the portal"""
        return (
            self.status == RepStatus.ACTIVE.value
            and self.portal_access_enabled
            and self.is_verified()
        )


class FieldRepWeeklyTarget(Base):
    __tablename__ = "field_rep_weekly_targets"

    id = Column(BigInteger, primary_key=True)
    rep_id = Column(String(128), ForeignKey("field_marketing_reps.rep_id", ondelete="CASCADE"), nullable=False, index=True)
    week_start_date = Column(Date, nullable=False)
    week_end_date = Column(Date, nullable=False)
    target_drivers = Column(Integer, nullable=False)
    target_riders = Column(Integer, nullable=False)
    achieved_drivers = Column(Integer, nullable=False, default=0)
    achieved_riders = Column(Integer, nullable=False, default=0)
    drivers_active_count = Column(Integer, nullable=False, default=0)
    riders_active_count = Column(Integer, nullable=False, default=0)
    total_revenue_generated = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    commission_earned = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    status = Column(String(32), nullable=False, default=TargetStatus.IN_PROGRESS.value, index=True)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    completed_at = Column(TIMESTAMP, nullable=True)
    
    # Relationships
    rep = relationship("FieldMarketingRep", back_populates="weekly_targets")

    __table_args__ = (
        Index("idx_field_targets_week", "week_start_date", "week_end_date"),
    )

    def is_target_met(self) -> bool:
        """Check if weekly target is met"""
        return (
            self.achieved_drivers >= self.target_drivers
            and self.achieved_riders >= self.target_riders
        )

    def completion_percentage(self) -> float:
        """Calculate completion percentage"""
        driver_pct = (self.achieved_drivers / self.target_drivers * 100) if self.target_drivers > 0 else 0
        rider_pct = (self.achieved_riders / self.target_riders * 100) if self.target_riders > 0 else 0
        return (driver_pct + rider_pct) / 2


class FieldRepReferral(Base):
    __tablename__ = "field_rep_referrals"

    id = Column(BigInteger, primary_key=True)
    rep_id = Column(String(128), ForeignKey("field_marketing_reps.rep_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(128), nullable=False, unique=True, index=True)
    user_type = Column(String(32), nullable=False, index=True)
    user_status = Column(String(32), nullable=False, default="REGISTERED")
    is_active = Column(Boolean, nullable=False, default=False, index=True)
    total_rides = Column(Integer, nullable=False, default=0)
    total_revenue = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    last_active_at = Column(TIMESTAMP, nullable=True)
    referred_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    activated_at = Column(TIMESTAMP, nullable=True)
    
    # Relationships
    rep = relationship("FieldMarketingRep", back_populates="referrals")


class FieldRepPerformanceReport(Base):
    __tablename__ = "field_rep_performance_reports"

    id = Column(BigInteger, primary_key=True)
    rep_id = Column(String(128), ForeignKey("field_marketing_reps.rep_id", ondelete="CASCADE"), nullable=False, index=True)
    report_period_start = Column(Date, nullable=False)
    report_period_end = Column(Date, nullable=False)
    total_referrals = Column(Integer, nullable=False, default=0)
    active_referrals = Column(Integer, nullable=False, default=0)
    inactive_referrals = Column(Integer, nullable=False, default=0)
    total_revenue_generated = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    total_commission_earned = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    targets_met_count = Column(Integer, nullable=False, default=0)
    targets_missed_count = Column(Integer, nullable=False, default=0)
    performance_score = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    recommendation = Column(String(32), nullable=False)
    termination_recommended = Column(Boolean, nullable=False, default=False)
    termination_reason = Column(Text, nullable=True)
    generated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)
    
    # Relationships
    rep = relationship("FieldMarketingRep", back_populates="performance_reports")


class FieldRepTroubleTicket(Base):
    __tablename__ = "field_rep_trouble_tickets"

    id = Column(BigInteger, primary_key=True)
    ticket_id = Column(String(128), nullable=False, unique=True)
    rep_id = Column(String(128), ForeignKey("field_marketing_reps.rep_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(128), nullable=False)
    user_type = Column(String(32), nullable=False)
    issue_category = Column(String(64), nullable=False)
    issue_description = Column(Text, nullable=False)
    priority = Column(String(32), nullable=False, default=TicketPriority.MEDIUM.value, index=True)
    status = Column(String(32), nullable=False, default=TicketStatus.OPEN.value, index=True)
    assigned_to_cto = Column(Boolean, nullable=False, default=False)
    cto_resolution = Column(Text, nullable=True)
    resolved_at = Column(TIMESTAMP, nullable=True)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    rep = relationship("FieldMarketingRep", back_populates="trouble_tickets")

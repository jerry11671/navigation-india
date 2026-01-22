"""Subscription models for multi-vehicle premium management"""
from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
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


class SubscriptionTier(str, Enum):
    FREE = "FREE"
    PREMIUM = "PREMIUM"


class SubscriptionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    SUSPENDED = "SUSPENDED"


class BillingCycle(str, Enum):
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"
    YEARLY = "YEARLY"


class NotificationType(str, Enum):
    EXPIRY_WARNING_7_DAYS = "EXPIRY_WARNING_7_DAYS"
    EXPIRY_WARNING_3_DAYS = "EXPIRY_WARNING_3_DAYS"
    EXPIRY_WARNING_1_DAY = "EXPIRY_WARNING_1_DAY"
    EXPIRED = "EXPIRED"
    RENEWAL_SUCCESS = "RENEWAL_SUCCESS"
    RENEWAL_FAILED = "RENEWAL_FAILED"
    CANCELLED = "CANCELLED"


class DriverVehicle(Base):
    __tablename__ = "driver_vehicles"

    id = Column(BigInteger, primary_key=True)
    driver_id = Column(String(128), nullable=False, index=True)
    vehicle_id = Column(String(128), nullable=False, unique=True, index=True)
    plate_number = Column(String(32), nullable=False, unique=True)
    vehicle_type = Column(String(64), nullable=False)
    manufacture_year = Column(Integer, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    verified_at = Column(TIMESTAMP, nullable=True)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    subscriptions = relationship("VehicleSubscription", back_populates="vehicle", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_driver_vehicles_active", "driver_id", "is_active"),
    )


class VehicleSubscription(Base):
    __tablename__ = "vehicle_subscriptions"

    id = Column(BigInteger, primary_key=True)
    vehicle_id = Column(String(128), ForeignKey("driver_vehicles.vehicle_id"), nullable=False, index=True)
    driver_id = Column(String(128), nullable=False, index=True)
    subscription_tier = Column(String(32), nullable=False, default=SubscriptionTier.FREE.value)
    status = Column(String(32), nullable=False, default=SubscriptionStatus.ACTIVE.value, index=True)
    billing_cycle = Column(String(32), nullable=False, default=BillingCycle.MONTHLY.value)
    amount_inr = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    auto_renew = Column(Boolean, nullable=False, default=True, index=True)
    started_at = Column(TIMESTAMP, nullable=False)
    expires_at = Column(TIMESTAMP, nullable=False, index=True)
    cancelled_at = Column(TIMESTAMP, nullable=True)
    cancellation_reason = Column(String(256), nullable=True)
    last_payment_id = Column(String(128), nullable=True)
    last_payment_at = Column(TIMESTAMP, nullable=True)
    next_billing_date = Column(TIMESTAMP, nullable=True)
    notification_sent_at = Column(TIMESTAMP, nullable=True)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vehicle = relationship("DriverVehicle", back_populates="subscriptions")
    notifications = relationship("SubscriptionNotification", back_populates="subscription", cascade="all, delete-orphan")
    payment_history = relationship("SubscriptionPaymentHistory", back_populates="subscription", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_vehicle_subs_auto_renew", "auto_renew", "expires_at"),
    )

    def is_premium(self) -> bool:
        return (
            self.subscription_tier == SubscriptionTier.PREMIUM.value
            and self.status == SubscriptionStatus.ACTIVE.value
            and self.expires_at > datetime.utcnow()
        )

    def days_until_expiry(self) -> int:
        if self.expires_at:
            delta = self.expires_at - datetime.utcnow()
            return max(0, delta.days)
        return 0


class SubscriptionNotification(Base):
    __tablename__ = "subscription_notifications"

    id = Column(BigInteger, primary_key=True)
    subscription_id = Column(BigInteger, ForeignKey("vehicle_subscriptions.id", ondelete="CASCADE"), nullable=False)
    vehicle_id = Column(String(128), nullable=False)
    driver_id = Column(String(128), nullable=False, index=True)
    notification_type = Column(String(64), nullable=False)
    days_until_expiry = Column(Integer, nullable=True)
    message = Column(Text, nullable=False)
    sent_at = Column(TIMESTAMP, nullable=False, index=True)
    acknowledged_at = Column(TIMESTAMP, nullable=True)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)

    # Relationships
    subscription = relationship("VehicleSubscription", back_populates="notifications")


class SubscriptionPaymentHistory(Base):
    __tablename__ = "subscription_payment_history"

    id = Column(BigInteger, primary_key=True)
    subscription_id = Column(BigInteger, ForeignKey("vehicle_subscriptions.id", ondelete="CASCADE"), nullable=False)
    vehicle_id = Column(String(128), nullable=False)
    driver_id = Column(String(128), nullable=False, index=True)
    payment_id = Column(String(128), nullable=False)
    amount_inr = Column(Numeric(12, 2), nullable=False)
    payment_method = Column(String(64), nullable=True)
    status = Column(String(32), nullable=False)
    billing_period_start = Column(TIMESTAMP, nullable=False)
    billing_period_end = Column(TIMESTAMP, nullable=False)
    paid_at = Column(TIMESTAMP, nullable=True, index=True)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)

    # Relationships
    subscription = relationship("VehicleSubscription", back_populates="payment_history")

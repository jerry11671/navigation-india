"""
Subscription Discount Models
Dynamic promotional discount system with admin control
"""

from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, Enum, ARRAY, Text, Index
from sqlalchemy.dialects.postgresql import ENUM as PgEnum
from datetime import datetime
from typing import Optional, List
import enum

from app.core.database import Base


class DiscountType(str, enum.Enum):
    """Discount type enumeration"""
    PERCENTAGE = "percentage"
    FLAT = "flat"


class TargetUserType(str, enum.Enum):
    """Target user type for discount"""
    NEW_ONLY = "new_only"
    EXISTING_ONLY = "existing_only"
    ALL = "all"


class SubscriptionDiscount(Base):
    """
    Promotional discounts for subscriptions
    Supports time-bound campaigns with targeting and usage limits
    """
    
    __tablename__ = "subscription_discounts"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Discount details
    discount_name = Column(String(200), nullable=False)
    discount_type = Column(
        PgEnum(DiscountType, name='discount_type_enum'),
        nullable=False
    )
    discount_value = Column(Numeric(10, 2), nullable=False)  # Percentage or flat amount
    
    # Targeting
    target_user_type = Column(
        PgEnum(TargetUserType, name='target_user_type_enum'),
        default=TargetUserType.ALL,
        nullable=False
    )
    target_plan = Column(String(50), nullable=True)  # NULL = all plans
    target_cities = Column(ARRAY(Text), nullable=True)  # NULL = all cities
    target_tier = Column(String(10), nullable=True)  # 'tier1', 'tier2', 'tier3', NULL = all
    
    # Validity period
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Promo code
    promo_code = Column(String(50), unique=True, nullable=True)
    require_code = Column(Boolean, default=False)
    
    # Usage limits
    max_total_redemptions = Column(Integer, nullable=True)  # NULL = unlimited
    max_per_user = Column(Integer, default=1)
    current_redemptions = Column(Integer, default=0)
    
    # Audit trail
    created_by = Column(Integer, nullable=False)  # Admin user ID
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        # Index for active discount lookup
        Index(
            'idx_active_discounts',
            'is_active', 'start_date', 'end_date',
            postgresql_where=Column('is_active') == True
        ),
        
        # Index for promo code lookup
        Index('idx_promo_code', 'promo_code', 'is_active'),
        
        # Index for targeting
        Index('idx_discount_targeting', 'target_plan', 'target_tier', 'target_user_type'),
    )
    
    def __repr__(self):
        return f"<SubscriptionDiscount(id={self.id}, name={self.discount_name}, code={self.promo_code})>"
    
    def is_valid(self) -> bool:
        """Check if discount is currently valid"""
        now = datetime.utcnow()
        
        if not self.is_active:
            return False
        
        if now < self.start_date or now > self.end_date:
            return False
        
        # Check redemption limits
        if self.max_total_redemptions and self.current_redemptions >= self.max_total_redemptions:
            return False
        
        return True
    
    def calculate_discount(self, original_price: float) -> float:
        """
        Calculate discount amount
        
        Args:
            original_price: Original subscription price
            
        Returns:
            Discount amount (not final price)
        """
        if self.discount_type == DiscountType.PERCENTAGE:
            return round(original_price * (float(self.discount_value) / 100), 2)
        else:
            return min(float(self.discount_value), original_price)  # Don't discount more than price
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'discount_name': self.discount_name,
            'discount_type': self.discount_type.value,
            'discount_value': float(self.discount_value),
            'target_user_type': self.target_user_type.value,
            'target_plan': self.target_plan,
            'target_cities': self.target_cities,
            'target_tier': self.target_tier,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'is_active': self.is_active,
            'promo_code': self.promo_code,
            'require_code': self.require_code,
            'max_total_redemptions': self.max_total_redemptions,
            'max_per_user': self.max_per_user,
            'current_redemptions': self.current_redemptions,
            'remaining_redemptions': (
                self.max_total_redemptions - self.current_redemptions 
                if self.max_total_redemptions else None
            ),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class SubscriptionDiscountUsage(Base):
    """
    Track discount usage for analytics and fraud prevention
    """
    
    __tablename__ = "subscription_discount_usage"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign keys
    discount_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    subscription_id = Column(Integer, nullable=False, index=True)
    
    # Pricing details
    discount_amount = Column(Numeric(10, 2), nullable=False)
    original_price = Column(Numeric(10, 2), nullable=False)
    final_price = Column(Numeric(10, 2), nullable=False)
    
    # Metadata
    promo_code_used = Column(String(50), nullable=True)
    user_city = Column(String(100), nullable=True)
    user_tier = Column(String(10), nullable=True)
    
    # Timestamp
    applied_at = Column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    
    # Indexes
    __table_args__ = (
        # Index for user's discount history
        Index('idx_user_discount_history', 'user_id', 'applied_at'),
        
        # Index for discount analytics
        Index('idx_discount_analytics', 'discount_id', 'applied_at'),
        
        # Index for fraud detection (multiple redemptions by same user)
        Index('idx_fraud_detection', 'discount_id', 'user_id'),
    )
    
    def __repr__(self):
        return (
            f"<SubscriptionDiscountUsage(id={self.id}, discount_id={self.discount_id}, "
            f"user_id={self.user_id}, discount={self.discount_amount})>"
        )
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'discount_id': self.discount_id,
            'user_id': self.user_id,
            'subscription_id': self.subscription_id,
            'discount_amount': float(self.discount_amount),
            'original_price': float(self.original_price),
            'final_price': float(self.final_price),
            'promo_code_used': self.promo_code_used,
            'user_city': self.user_city,
            'user_tier': self.user_tier,
            'applied_at': self.applied_at.isoformat() if self.applied_at else None
        }


# Trigger to increment redemption count
DISCOUNT_USAGE_TRIGGER = """
CREATE OR REPLACE FUNCTION increment_discount_redemption()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE subscription_discounts
    SET current_redemptions = current_redemptions + 1
    WHERE id = NEW.discount_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS discount_usage_trigger ON subscription_discount_usage;
CREATE TRIGGER discount_usage_trigger
AFTER INSERT ON subscription_discount_usage
FOR EACH ROW EXECUTE FUNCTION increment_discount_redemption();
"""

# Auto-deactivate expired discounts (run via cron job)
DEACTIVATE_EXPIRED_DISCOUNTS = """
-- Run daily to auto-deactivate expired discounts
UPDATE subscription_discounts
SET is_active = false
WHERE is_active = true 
  AND end_date < NOW();
"""

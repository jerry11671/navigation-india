"""
Bid database model with unique constraints and audit trail
Prevents duplicate bids and gaming (Fix #8)
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Enum, Boolean, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import enum

from app.core.database import Base


class BidStatus(str, enum.Enum):
    """Bid status enumeration"""
    ACTIVE = "ACTIVE"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    WITHDRAWN = "WITHDRAWN"


class Bid(Base):
    """
    Bid model for auction system
    
    Implements:
    - Unique constraint (auction_id, driver_id) to prevent duplicate bids (Fix #8)
    - TTL expiry for automatic cleanup (Fix #2)
    - ML score caching for fast retrieval (Fix #6)
    - Immutable audit trail (no DELETE, UPDATE for status only)
    """
    
    __tablename__ = "bids"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    bid_id = Column(String(200), unique=True, nullable=False, index=True)
    
    # Foreign keys
    auction_id = Column(String(100), nullable=False, index=True)
    driver_id = Column(Integer, nullable=False, index=True)
    
    # Bid details
    amount = Column(Float, nullable=False)
    
    # Driver data snapshot (denormalized for audit trail)
    driver_data = Column(JSON, nullable=True)
    
    # ML score (cached for fast ranking - Fix #6)
    ml_score = Column(Float, nullable=False, index=True)
    ml_model_version = Column(String(20), default="v1")
    
    # Status
    status = Column(
        Enum(BidStatus),
        default=BidStatus.ACTIVE,
        nullable=False,
        index=True
    )
    
    # Rank information (updated when displayed to customer)
    current_rank = Column(Integer, nullable=True)
    rank_updated_at = Column(DateTime, nullable=True)
    
    # Customer interaction
    viewed_by_customer = Column(Boolean, default=False)
    viewed_at = Column(DateTime, nullable=True)
    
    # Outcome tracking (for ML learning)
    was_accepted = Column(Boolean, default=False)
    customer_rating = Column(Float, nullable=True)  # If ride completed
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Audit trail
    created_by = Column(String(50), default="system")
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(200), nullable=True)
    
    # Constraints
    __table_args__ = (
        # UNIQUE constraint prevents duplicate bids from same driver (Fix #8)
        UniqueConstraint('auction_id', 'driver_id', name='uq_auction_driver_bid'),
        
        # Composite index for fast auction bid retrieval
        Index('idx_auction_bids_active', 'auction_id', 'status', 'ml_score'),
        
        # Index for driver's bid history
        Index('idx_driver_bids', 'driver_id', 'created_at'),
        
        # Index for expired bids cleanup
        Index('idx_expired_bids', 'status', 'expires_at'),
        
        # Index for ML learning (accepted bids with ratings)
        Index('idx_ml_learning', 'was_accepted', 'customer_rating', 'created_at'),
    )
    
    def __repr__(self):
        return (
            f"<Bid(id={self.bid_id}, auction={self.auction_id}, "
            f"driver={self.driver_id}, amount={self.amount}, score={self.ml_score:.4f})>"
        )
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'bid_id': self.bid_id,
            'auction_id': self.auction_id,
            'driver_id': self.driver_id,
            'amount': self.amount,
            'driver_data': self.driver_data,
            'ml_score': self.ml_score,
            'ml_model_version': self.ml_model_version,
            'status': self.status.value,
            'current_rank': self.current_rank,
            'viewed_by_customer': self.viewed_by_customer,
            'was_accepted': self.was_accepted,
            'customer_rating': self.customer_rating,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None
        }


# Prevent bid deletion (RBI 7-year retention)
BID_IMMUTABLE_TRIGGER = """
CREATE OR REPLACE FUNCTION prevent_bid_deletion()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Bids cannot be deleted (7-year RBI retention required)';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS bid_immutable_trigger ON bids;
CREATE TRIGGER bid_immutable_trigger
BEFORE DELETE ON bids
FOR EACH ROW EXECUTE FUNCTION prevent_bid_deletion();
"""

# Auto-update auction.total_bids on bid insert
BID_COUNT_TRIGGER = """
CREATE OR REPLACE FUNCTION update_auction_bid_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE auctions
        SET total_bids = total_bids + 1
        WHERE auction_id = NEW.auction_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS bid_count_trigger ON bids;
CREATE TRIGGER bid_count_trigger
AFTER INSERT ON bids
FOR EACH ROW EXECUTE FUNCTION update_auction_bid_count();
"""

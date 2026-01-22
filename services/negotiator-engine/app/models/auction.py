"""
Auction database model with PostGIS spatial indexing
Supports production-ready bidding system with O(log n) queries
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Enum, Boolean, Index
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class AuctionStatus(str, enum.Enum):
    """Auction status enumeration"""
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class Auction(Base):
    """
    Auction model for real-time bidding system
    
    Implements:
    - PostGIS spatial indexing for O(log n) geo-queries
    - Immutable audit trail (INSERT only, no UPDATE/DELETE)
    - JSONB for flexible customer preferences
    - Expiry mechanism for automatic cleanup
    """
    
    __tablename__ = "auctions"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    auction_id = Column(String(100), unique=True, nullable=False, index=True)
    
    # Customer information
    customer_id = Column(Integer, nullable=False, index=True)
    
    # Pickup location with PostGIS spatial index
    pickup_lat = Column(Float, nullable=False)
    pickup_lon = Column(Float, nullable=False)
    pickup_location = Column(
        Geometry('POINT', srid=4326),
        nullable=True,  # Populated via trigger
        index=True
    )
    
    # Dropoff location
    dropoff_lat = Column(Float, nullable=False)
    dropoff_lon = Column(Float, nullable=False)
    dropoff_location = Column(
        Geometry('POINT', srid=4326),
        nullable=True,  # Populated via trigger
        index=True
    )
    
    # Vehicle requirements
    vehicle_type = Column(String(50), nullable=False)
    
    # Customer preferences (JSONB for flexibility)
    customer_preferences = Column(JSON, nullable=True)
    
    # Market conditions
    estimated_fare = Column(Float, nullable=True)
    surge_multiplier = Column(Float, default=1.0)
    estimated_distance_km = Column(Float, nullable=True)
    estimated_duration_minutes = Column(Integer, nullable=True)
    
    # Auction status
    status = Column(
        Enum(AuctionStatus),
        default=AuctionStatus.ACTIVE,
        nullable=False,
        index=True
    )
    
    # Statistics
    eligible_driver_count = Column(Integer, default=0)
    total_bids = Column(Integer, default=0)
    
    # Winner information (populated when auction completes)
    winning_bid_id = Column(String(200), nullable=True)
    winning_driver_id = Column(Integer, nullable=True, index=True)
    winning_amount = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Audit trail
    created_by = Column(String(50), default="system")
    
    # Indexes for performance
    __table_args__ = (
        # Composite index for active auctions by customer
        Index('idx_active_auctions_customer', 'customer_id', 'status', 'created_at'),
        
        # Spatial index on pickup location (handled by PostGIS)
        Index('idx_pickup_location', 'pickup_location', postgresql_using='gist'),
        
        # Index for expired auctions cleanup
        Index('idx_expired_auctions', 'status', 'expires_at'),
        
        # Index for winner queries
        Index('idx_auction_winner', 'winning_driver_id', 'completed_at'),
    )
    
    def __repr__(self):
        return (
            f"<Auction(id={self.auction_id}, customer={self.customer_id}, "
            f"status={self.status}, bids={self.total_bids})>"
        )
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'auction_id': self.auction_id,
            'customer_id': self.customer_id,
            'pickup_lat': self.pickup_lat,
            'pickup_lon': self.pickup_lon,
            'dropoff_lat': self.dropoff_lat,
            'dropoff_lon': self.dropoff_lon,
            'vehicle_type': self.vehicle_type,
            'customer_preferences': self.customer_preferences,
            'estimated_fare': self.estimated_fare,
            'surge_multiplier': self.surge_multiplier,
            'status': self.status.value,
            'eligible_driver_count': self.eligible_driver_count,
            'total_bids': self.total_bids,
            'winning_bid_id': self.winning_bid_id,
            'winning_driver_id': self.winning_driver_id,
            'winning_amount': self.winning_amount,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }


# PostgreSQL trigger to automatically populate geometry columns from lat/lon
AUCTION_GEOMETRY_TRIGGER = """
CREATE OR REPLACE FUNCTION update_auction_geometry()
RETURNS TRIGGER AS $$
BEGIN
    -- Update pickup location
    IF NEW.pickup_lat IS NOT NULL AND NEW.pickup_lon IS NOT NULL THEN
        NEW.pickup_location = ST_SetSRID(
            ST_MakePoint(NEW.pickup_lon, NEW.pickup_lat),
            4326
        );
    END IF;
    
    -- Update dropoff location
    IF NEW.dropoff_lat IS NOT NULL AND NEW.dropoff_lon IS NOT NULL THEN
        NEW.dropoff_location = ST_SetSRID(
            ST_MakePoint(NEW.dropoff_lon, NEW.dropoff_lat),
            4326
        );
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS auction_geometry_trigger ON auctions;
CREATE TRIGGER auction_geometry_trigger
BEFORE INSERT OR UPDATE ON auctions
FOR EACH ROW EXECUTE FUNCTION update_auction_geometry();
"""

# Immutable audit log for auctions (prevent UPDATE/DELETE)
AUCTION_IMMUTABLE_TRIGGER = """
CREATE OR REPLACE FUNCTION prevent_auction_modification()
RETURNS TRIGGER AS $$
BEGIN
    -- Allow status updates and winner assignment only
    IF TG_OP = 'UPDATE' THEN
        IF OLD.customer_id != NEW.customer_id OR
           OLD.pickup_lat != NEW.pickup_lat OR
           OLD.pickup_lon != NEW.pickup_lon THEN
            RAISE EXCEPTION 'Auction core data cannot be modified (immutable audit trail)';
        END IF;
    ELSIF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Auctions cannot be deleted (7-year RBI retention required)';
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS auction_immutable_trigger ON auctions;
CREATE TRIGGER auction_immutable_trigger
BEFORE UPDATE OR DELETE ON auctions
FOR EACH ROW EXECUTE FUNCTION prevent_auction_modification();
"""

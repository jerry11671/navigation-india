"""
Driver Assignment Engine - Level 2100
Handles driver assignment for auction and non-auction bookings.

Assignment Methods:
1. Auction Winner - Lowest bidder wins for auction-enabled vehicles
2. Proximity + Rating - Best available driver for fixed-price vehicles
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4


class AssignmentMethod(str, Enum):
    AUCTION_WINNER = "auction_winner"
    PROXIMITY_RATING = "proximity_rating"
    MANUAL = "manual"


class DriverStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    ON_RIDE = "on_ride"


@dataclass
class DriverLocation:
    driver_id: str
    lat: float
    lng: float
    heading: float  # Direction in degrees
    speed: float    # km/h
    accuracy: float # meters
    timestamp: datetime


@dataclass
class DriverProfile:
    driver_id: str
    name: str
    phone: str
    rating: float
    total_rides: int
    acceptance_rate: float
    cancellation_rate: float
    vehicle_number: str
    vehicle_type: str
    status: DriverStatus
    location: Optional[DriverLocation] = None
    
    # Capabilities
    supported_phases: List[int] = field(default_factory=lambda: [1, 2])
    supported_vehicle_ids: List[str] = field(default_factory=list)
    
    # Documents
    dl_verified: bool = False
    rc_verified: bool = False
    insurance_valid: bool = False
    permit_valid: bool = False
    
    # Preferences
    preferred_areas: List[str] = field(default_factory=list)
    max_distance_km: float = 50.0
    
    # Certification (6-month validity)
    certification_tier: str = "none"  # none, certified_driver, professional_driver, elite_driver
    certification_score: float = 0.0  # Quiz average (0-100)
    certification_expires_at: Optional[datetime] = None
    certification_days_remaining: int = 0
    
    # Certification-based privileges
    priority_boost: float = 0.0  # Added to matching score
    premium_rides_enabled: bool = False
    corporate_rides_enabled: bool = False
    airport_priority: bool = False
    incentive_multiplier: float = 1.0


@dataclass
class AuctionBid:
    bid_id: str
    auction_id: str
    driver_id: str
    bid_amount: Decimal
    timestamp: datetime
    is_winner: bool = False


@dataclass
class Auction:
    auction_id: str
    booking_id: str
    vehicle_id: str
    min_bid: Decimal
    max_bid: Decimal
    base_fare: Decimal
    
    status: str = "active"  # active, completed, expired, cancelled
    
    bids: List[AuctionBid] = field(default_factory=list)
    current_lowest_bid: Optional[Decimal] = None
    winner_driver_id: Optional[str] = None
    winning_bid: Optional[Decimal] = None
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(minutes=5))
    completed_at: Optional[datetime] = None


@dataclass
class AssignmentResult:
    success: bool
    booking_id: str
    driver_id: Optional[str] = None
    driver_name: Optional[str] = None
    driver_rating: Optional[float] = None
    vehicle_number: Optional[str] = None
    assignment_method: Optional[AssignmentMethod] = None
    bid_amount: Optional[Decimal] = None
    eta_minutes: Optional[float] = None
    distance_km: Optional[float] = None
    error: Optional[str] = None
    candidates_evaluated: int = 0


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in km"""
    R = 6371
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_lat / 2) ** 2 +
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


class DriverAssignmentEngine:
    """
    Driver Assignment Engine
    
    Handles:
    1. Auction management and winner selection
    2. Proximity-based driver search
    3. Rating-weighted driver scoring
    4. Driver availability checking
    """
    
    # Scoring weights for proximity + rating algorithm
    WEIGHT_DISTANCE = 0.4      # 40% weight to distance
    WEIGHT_RATING = 0.3        # 30% weight to rating
    WEIGHT_ACCEPTANCE = 0.15   # 15% weight to acceptance rate
    WEIGHT_EXPERIENCE = 0.15   # 15% weight to experience (total rides)
    
    # Thresholds
    MAX_SEARCH_RADIUS_KM = 10.0
    MIN_RATING = 3.5
    MIN_ACCEPTANCE_RATE = 0.7
    MAX_CANCELLATION_RATE = 0.15
    
    # ETA calculation
    AVG_SPEED_CITY_KMH = 20.0
    
    def __init__(self, redis_client=None, db_client=None, notification_service=None):
        self.redis = redis_client
        self.db = db_client
        self.notifications = notification_service
        
        # In-memory stores (replace with Redis/DB in production)
        self._drivers: Dict[str, DriverProfile] = {}
        self._auctions: Dict[str, Auction] = {}
        self._driver_locations: Dict[str, DriverLocation] = {}
    
    # =========================================================================
    # AUCTION MANAGEMENT
    # =========================================================================
    
    async def create_auction(
        self,
        booking_id: str,
        vehicle_id: str,
        base_fare: Decimal,
        min_bid: Decimal,
        max_bid: Decimal,
        duration_minutes: int = 5,
    ) -> Auction:
        """Create a new auction for a booking"""
        auction = Auction(
            auction_id=f"AUC{uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            vehicle_id=vehicle_id,
            base_fare=base_fare,
            min_bid=min_bid,
            max_bid=max_bid,
            expires_at=datetime.utcnow() + timedelta(minutes=duration_minutes),
        )
        
        self._auctions[auction.auction_id] = auction
        
        # Notify nearby drivers
        await self._notify_drivers_of_auction(auction)
        
        return auction
    
    async def place_bid(
        self,
        auction_id: str,
        driver_id: str,
        bid_amount: Decimal,
    ) -> Tuple[bool, str, bool]:
        """
        Place a bid in an auction.
        
        Returns: (success, message, is_lowest)
        """
        auction = self._auctions.get(auction_id)
        if not auction:
            return False, "Auction not found", False
        
        if auction.status != "active":
            return False, "Auction is not active", False
        
        if datetime.utcnow() > auction.expires_at:
            auction.status = "expired"
            return False, "Auction has expired", False
        
        if bid_amount < auction.min_bid or bid_amount > auction.max_bid:
            return False, f"Bid must be between ₹{auction.min_bid} and ₹{auction.max_bid}", False
        
        # Check if driver already bid
        existing_bid = next((b for b in auction.bids if b.driver_id == driver_id), None)
        if existing_bid:
            # Update existing bid (only if lower)
            if bid_amount >= existing_bid.bid_amount:
                return False, "New bid must be lower than your previous bid", False
            existing_bid.bid_amount = bid_amount
            existing_bid.timestamp = datetime.utcnow()
        else:
            # New bid
            bid = AuctionBid(
                bid_id=f"BID{uuid4().hex[:8].upper()}",
                auction_id=auction_id,
                driver_id=driver_id,
                bid_amount=bid_amount,
                timestamp=datetime.utcnow(),
            )
            auction.bids.append(bid)
        
        # Update lowest bid
        is_lowest = False
        if auction.current_lowest_bid is None or bid_amount < auction.current_lowest_bid:
            auction.current_lowest_bid = bid_amount
            is_lowest = True
        
        return True, "Bid placed successfully", is_lowest
    
    async def complete_auction(self, auction_id: str) -> AssignmentResult:
        """
        Complete auction and determine winner.
        Winner is the lowest bidder.
        """
        auction = self._auctions.get(auction_id)
        if not auction:
            return AssignmentResult(
                success=False,
                booking_id="",
                error="Auction not found",
            )
        
        if not auction.bids:
            auction.status = "expired"
            return AssignmentResult(
                success=False,
                booking_id=auction.booking_id,
                error="No bids received",
                candidates_evaluated=0,
            )
        
        # Sort bids by amount (lowest first), then by timestamp (earliest first)
        sorted_bids = sorted(auction.bids, key=lambda b: (b.bid_amount, b.timestamp))
        
        # Winner is lowest bidder
        winner_bid = sorted_bids[0]
        winner_bid.is_winner = True
        
        auction.status = "completed"
        auction.winner_driver_id = winner_bid.driver_id
        auction.winning_bid = winner_bid.bid_amount
        auction.completed_at = datetime.utcnow()
        
        # Get driver details
        driver = self._drivers.get(winner_bid.driver_id)
        driver_location = self._driver_locations.get(winner_bid.driver_id)
        
        # Calculate ETA
        eta_minutes = 10.0  # Default
        distance_km = 0.0
        if driver_location:
            # TODO: Get pickup location from booking
            # For now, use placeholder
            distance_km = 5.0
            eta_minutes = (distance_km / self.AVG_SPEED_CITY_KMH) * 60
        
        # Notify winner
        if self.notifications:
            await self.notifications.notify_auction_won(
                driver_id=winner_bid.driver_id,
                booking_id=auction.booking_id,
                winning_bid=float(winner_bid.bid_amount),
            )
        
        # Notify losers
        for bid in sorted_bids[1:]:
            if self.notifications:
                notification = self.notifications.create_notification(
                    user_id=bid.driver_id,
                    user_type="driver",
                    notification_type=self.notifications.NotificationType.AUCTION_LOST if hasattr(self.notifications, 'NotificationType') else "auction_lost",
                    title="Bid Not Selected",
                    body=f"A lower bid of ₹{winner_bid.bid_amount} was selected.",
                )
                await self.notifications.send(notification)
        
        return AssignmentResult(
            success=True,
            booking_id=auction.booking_id,
            driver_id=winner_bid.driver_id,
            driver_name=driver.name if driver else "Driver",
            driver_rating=driver.rating if driver else 4.5,
            vehicle_number=driver.vehicle_number if driver else "XX00XX0000",
            assignment_method=AssignmentMethod.AUCTION_WINNER,
            bid_amount=winner_bid.bid_amount,
            eta_minutes=eta_minutes,
            distance_km=distance_km,
            candidates_evaluated=len(auction.bids),
        )
    
    async def _notify_drivers_of_auction(self, auction: Auction):
        """Notify nearby eligible drivers about new auction"""
        # TODO: Get pickup location from booking
        # For now, notify all online drivers with matching vehicle type
        
        eligible_drivers = [
            d for d in self._drivers.values()
            if d.status == DriverStatus.ONLINE
            and auction.vehicle_id in d.supported_vehicle_ids
        ]
        
        if self.notifications:
            for driver in eligible_drivers:
                await self.notifications.notify_new_booking_request(
                    driver_id=driver.driver_id,
                    booking_id=auction.booking_id,
                    pickup_address="Pickup Location",  # TODO: Get from booking
                    fare=float(auction.base_fare),
                )
    
    # =========================================================================
    # PROXIMITY + RATING ASSIGNMENT
    # =========================================================================
    
    async def assign_by_proximity_rating(
        self,
        booking_id: str,
        vehicle_id: str,
        pickup_lat: float,
        pickup_lng: float,
        fare: Decimal,
    ) -> AssignmentResult:
        """
        Assign driver based on proximity and rating.
        Used for non-auction (fixed price) bookings.
        
        Scoring formula:
        score = (distance_score * 0.4) + (rating_score * 0.3) + 
                (acceptance_score * 0.15) + (experience_score * 0.15)
        """
        # Find eligible drivers
        eligible_drivers = await self._find_eligible_drivers(
            vehicle_id=vehicle_id,
            pickup_lat=pickup_lat,
            pickup_lng=pickup_lng,
        )
        
        if not eligible_drivers:
            return AssignmentResult(
                success=False,
                booking_id=booking_id,
                error="No drivers available",
                candidates_evaluated=0,
            )
        
        # Score each driver
        scored_drivers = []
        for driver, distance in eligible_drivers:
            score = self._calculate_driver_score(driver, distance)
            scored_drivers.append((driver, distance, score))
        
        # Sort by score (highest first)
        scored_drivers.sort(key=lambda x: x[2], reverse=True)
        
        # Select best driver
        best_driver, best_distance, best_score = scored_drivers[0]
        
        # Calculate ETA
        eta_minutes = (best_distance / self.AVG_SPEED_CITY_KMH) * 60
        
        # Notify driver
        if self.notifications:
            await self.notifications.notify_new_booking_request(
                driver_id=best_driver.driver_id,
                booking_id=booking_id,
                pickup_address="Pickup Location",
                fare=float(fare),
            )
        
        return AssignmentResult(
            success=True,
            booking_id=booking_id,
            driver_id=best_driver.driver_id,
            driver_name=best_driver.name,
            driver_rating=best_driver.rating,
            vehicle_number=best_driver.vehicle_number,
            assignment_method=AssignmentMethod.PROXIMITY_RATING,
            bid_amount=fare,
            eta_minutes=eta_minutes,
            distance_km=best_distance,
            candidates_evaluated=len(eligible_drivers),
        )
    
    async def _find_eligible_drivers(
        self,
        vehicle_id: str,
        pickup_lat: float,
        pickup_lng: float,
        ride_category: str = "standard",
    ) -> List[Tuple[DriverProfile, float]]:
        """
        Find eligible drivers within search radius.
        
        ride_category: standard, premium, corporate, airport, outstation
        Certification requirements:
        - standard: No certification required
        - premium: Professional or Elite certification required
        - corporate: Professional or Elite certification required
        - airport: Elite certification required (priority)
        - outstation: Basic+ certification required
        """
        eligible = []
        
        for driver_id, driver in self._drivers.items():
            # Check status
            if driver.status != DriverStatus.ONLINE:
                continue
            
            # Check vehicle support
            if vehicle_id not in driver.supported_vehicle_ids:
                continue
            
            # Check minimum requirements
            if driver.rating < self.MIN_RATING:
                continue
            if driver.acceptance_rate < self.MIN_ACCEPTANCE_RATE:
                continue
            if driver.cancellation_rate > self.MAX_CANCELLATION_RATE:
                continue
            
            # Check documents
            if not all([driver.dl_verified, driver.rc_verified, driver.insurance_valid]):
                continue
            
            # Check certification requirements for ride category
            if not self._check_certification_for_category(driver, ride_category):
                continue
            
            # Check distance
            location = self._driver_locations.get(driver_id)
            if not location:
                continue
            
            distance = haversine_distance(
                pickup_lat, pickup_lng,
                location.lat, location.lng,
            )
            
            # Apply search radius bonus for certified drivers
            max_radius = self.MAX_SEARCH_RADIUS_KM
            if driver.certification_tier == "elite_driver":
                max_radius += 2.0  # Elite drivers visible from 2km further
            elif driver.certification_tier == "professional_driver":
                max_radius += 1.0
            elif driver.certification_tier == "certified_driver":
                max_radius += 0.5
            
            if distance > max_radius:
                continue
            
            eligible.append((driver, distance))
        
        return eligible
    
    def _check_certification_for_category(
        self, driver: DriverProfile, category: str
    ) -> bool:
        """
        Check if driver's certification allows them to accept this ride category.
        
        Returns True if eligible, False otherwise.
        """
        # Standard rides - no certification required
        if category == "standard":
            return True
        
        # Check if certification is valid (not expired)
        if driver.certification_days_remaining <= 0:
            # Expired certification - only standard rides allowed
            return category == "standard"
        
        tier = driver.certification_tier
        
        # Premium rides - Professional or Elite required
        if category == "premium":
            return tier in ("professional_driver", "elite_driver")
        
        # Corporate rides - Professional or Elite required
        if category == "corporate":
            return tier in ("professional_driver", "elite_driver")
        
        # Airport priority - Elite required
        if category == "airport":
            return tier == "elite_driver"
        
        # Outstation - Basic+ required
        if category == "outstation":
            return tier in ("certified_driver", "professional_driver", "elite_driver")
        
        return True
    
    def _calculate_driver_score(self, driver: DriverProfile, distance: float) -> float:
        """
        Calculate driver score for assignment.
        
        Higher score = better candidate.
        
        Certification boost is applied on top of base score:
        - Basic (certified_driver): +5% boost
        - Professional: +15% boost  
        - Elite: +25% boost
        - Score 90%+: Additional +5-10% boost
        """
        # Distance score (closer = higher score)
        # Normalize: 0km = 1.0, MAX_SEARCH_RADIUS = 0.0
        distance_score = max(0, 1 - (distance / self.MAX_SEARCH_RADIUS_KM))
        
        # Rating score (normalize 3.5-5.0 to 0-1)
        rating_score = (driver.rating - 3.5) / 1.5
        rating_score = max(0, min(1, rating_score))
        
        # Acceptance rate score (already 0-1)
        acceptance_score = driver.acceptance_rate
        
        # Experience score (normalize based on rides)
        # 0 rides = 0, 1000+ rides = 1.0
        experience_score = min(1, driver.total_rides / 1000)
        
        # Weighted sum (base score)
        base_score = (
            distance_score * self.WEIGHT_DISTANCE +
            rating_score * self.WEIGHT_RATING +
            acceptance_score * self.WEIGHT_ACCEPTANCE +
            experience_score * self.WEIGHT_EXPERIENCE
        )
        
        # Apply certification priority boost
        # This gives certified drivers an advantage in matching
        certification_boost = driver.priority_boost
        
        # Check if certification is still valid (not expired)
        if driver.certification_days_remaining <= 0:
            certification_boost = 0  # No boost for expired certifications
        elif driver.certification_days_remaining <= 7:
            certification_boost *= 0.5  # Reduced boost when expiring soon
        
        total_score = base_score + certification_boost
        
        return min(1.0, total_score)  # Cap at 1.0
    
    # =========================================================================
    # DRIVER MANAGEMENT
    # =========================================================================
    
    async def register_driver(self, driver: DriverProfile):
        """Register or update driver profile"""
        self._drivers[driver.driver_id] = driver
    
    async def update_driver_location(self, location: DriverLocation):
        """Update driver's current location"""
        self._driver_locations[location.driver_id] = location
        
        # Also update in driver profile
        if location.driver_id in self._drivers:
            self._drivers[location.driver_id].location = location
    
    async def update_driver_status(self, driver_id: str, status: DriverStatus):
        """Update driver's online status"""
        if driver_id in self._drivers:
            self._drivers[driver_id].status = status
    
    async def get_nearby_drivers(
        self,
        lat: float,
        lng: float,
        radius_km: float = 5.0,
        vehicle_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Get nearby available drivers for customer display"""
        nearby = []
        
        for driver_id, location in self._driver_locations.items():
            driver = self._drivers.get(driver_id)
            if not driver or driver.status != DriverStatus.ONLINE:
                continue
            
            if vehicle_id and vehicle_id not in driver.supported_vehicle_ids:
                continue
            
            distance = haversine_distance(lat, lng, location.lat, location.lng)
            if distance > radius_km:
                continue
            
            eta_minutes = (distance / self.AVG_SPEED_CITY_KMH) * 60
            
            nearby.append({
                "driver_id": driver_id,
                "lat": location.lat,
                "lng": location.lng,
                "heading": location.heading,
                "distance_km": round(distance, 2),
                "eta_minutes": round(eta_minutes, 0),
                "rating": driver.rating,
                "vehicle_type": driver.vehicle_type,
            })
        
        # Sort by distance
        nearby.sort(key=lambda x: x["distance_km"])
        
        return nearby[:limit]
    
    # =========================================================================
    # CUSTOMER CHOICE (Multiple options)
    # =========================================================================
    
    async def get_driver_options(
        self,
        booking_id: str,
        vehicle_id: str,
        pickup_lat: float,
        pickup_lng: float,
        fare: Decimal,
        max_options: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Get multiple driver options for customer to choose from.
        Returns top N drivers by score.
        """
        eligible = await self._find_eligible_drivers(
            vehicle_id=vehicle_id,
            pickup_lat=pickup_lat,
            pickup_lng=pickup_lng,
        )
        
        if not eligible:
            return []
        
        # Score and sort
        scored = []
        for driver, distance in eligible:
            score = self._calculate_driver_score(driver, distance)
            eta_minutes = (distance / self.AVG_SPEED_CITY_KMH) * 60
            
            scored.append({
                "driver_id": driver.driver_id,
                "driver_name": driver.name,
                "rating": driver.rating,
                "total_rides": driver.total_rides,
                "vehicle_number": driver.vehicle_number,
                "vehicle_type": driver.vehicle_type,
                "distance_km": round(distance, 2),
                "eta_minutes": round(eta_minutes, 0),
                "score": round(score, 3),
                "fare": float(fare),
            })
        
        scored.sort(key=lambda x: x["score"], reverse=True)
        
        return scored[:max_options]
    
    async def customer_select_driver(
        self,
        booking_id: str,
        driver_id: str,
        fare: Decimal,
    ) -> AssignmentResult:
        """Customer selects a specific driver from options"""
        driver = self._drivers.get(driver_id)
        if not driver:
            return AssignmentResult(
                success=False,
                booking_id=booking_id,
                error="Driver not found",
            )
        
        if driver.status != DriverStatus.ONLINE:
            return AssignmentResult(
                success=False,
                booking_id=booking_id,
                error="Driver is no longer available",
            )
        
        location = self._driver_locations.get(driver_id)
        distance_km = 5.0  # Default
        if location:
            # TODO: Get pickup location from booking
            pass
        
        eta_minutes = (distance_km / self.AVG_SPEED_CITY_KMH) * 60
        
        # Notify driver
        if self.notifications:
            await self.notifications.notify_new_booking_request(
                driver_id=driver_id,
                booking_id=booking_id,
                pickup_address="Pickup Location",
                fare=float(fare),
            )
        
        return AssignmentResult(
            success=True,
            booking_id=booking_id,
            driver_id=driver_id,
            driver_name=driver.name,
            driver_rating=driver.rating,
            vehicle_number=driver.vehicle_number,
            assignment_method=AssignmentMethod.MANUAL,
            bid_amount=fare,
            eta_minutes=eta_minutes,
            distance_km=distance_km,
            candidates_evaluated=1,
        )

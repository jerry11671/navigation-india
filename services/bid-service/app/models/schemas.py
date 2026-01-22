"""
Pydantic schemas for bid service
"""
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class VehicleType(str, Enum):
    AUTO = "auto"
    SEDAN = "sedan"
    SUV = "suv"
    BIKE = "bike"


class RideRequestStatus(str, Enum):
    BIDDING_OPEN = "BIDDING_OPEN"
    BIDDING_CLOSED = "BIDDING_CLOSED"
    DRIVER_MATCHED = "DRIVER_MATCHED"
    DRIVER_EN_ROUTE = "DRIVER_EN_ROUTE"
    ARRIVED = "ARRIVED"
    RIDE_STARTED = "RIDE_STARTED"
    RIDE_COMPLETED = "RIDE_COMPLETED"
    CANCELLED_CUSTOMER = "CANCELLED_CUSTOMER"
    CANCELLED_DRIVER = "CANCELLED_DRIVER"
    CANCELLED_NO_BIDS = "CANCELLED_NO_BIDS"
    DISPUTED = "DISPUTED"


class BidStatus(str, Enum):
    PENDING = "PENDING"
    RANKED = "RANKED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    WITHDRAWN = "WITHDRAWN"


class LocationSchema(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    address: str


class CreateRideRequestSchema(BaseModel):
    """Schema for creating a new ride request"""
    customer_id: str
    pickup_location: LocationSchema
    drop_location: LocationSchema
    vehicle_type: VehicleType
    max_budget: Optional[Decimal] = None
    bid_deadline_seconds: int = Field(default=30, ge=10, le=300)
    auto_select_enabled: bool = True
    min_bids_required: int = Field(default=1, ge=1)
    state_code: str = Field(default="KA")  # Karnataka default
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @validator('max_budget')
    def validate_max_budget(cls, v):
        if v and v <= 0:
            raise ValueError('max_budget must be positive')
        return v


class RideRequestSchema(BaseModel):
    """Complete ride request schema"""
    id: str
    customer_id: str
    pickup_location: LocationSchema
    drop_location: LocationSchema
    vehicle_type: VehicleType
    estimated_distance_km: Optional[Decimal]
    estimated_duration_min: Optional[int]
    estimated_base_fare: Optional[Decimal]
    max_budget: Optional[Decimal]
    surge_multiplier: Decimal = Decimal("1.0")
    bid_deadline: datetime
    auto_select_enabled: bool
    min_bids_required: int
    status: RideRequestStatus
    winning_bid_id: Optional[str] = None
    matched_driver_id: Optional[str] = None
    state_code: str
    compliance_validated: bool = False
    created_at: datetime
    bidding_closed_at: Optional[datetime] = None
    matched_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


class SubmitBidSchema(BaseModel):
    """Schema for driver submitting a bid"""
    driver_id: str
    ride_request_id: str
    bid_amount: Decimal = Field(..., gt=0)
    estimated_pickup_time: int = Field(..., ge=1, le=60)  # minutes
    message: Optional[str] = Field(None, max_length=200)
    
    @validator('bid_amount')
    def validate_bid_amount(cls, v):
        if v <= 0:
            raise ValueError('bid_amount must be positive')
        if v > 10000:  # Max ₹10,000 per ride
            raise ValueError('bid_amount exceeds maximum allowed')
        return v


class BidPricingBreakdown(BaseModel):
    """Detailed pricing breakdown for a bid"""
    base_fare: Decimal
    distance_charge: Decimal
    time_charge: Decimal
    surge_charge: Decimal = Decimal("0")
    commission_rate: Decimal
    commission_amount: Decimal
    gst_on_commission: Decimal
    driver_net_earnings: Decimal


class BidSchema(BaseModel):
    """Complete bid schema"""
    id: str
    ride_request_id: str
    driver_id: str
    bid_amount: Decimal
    estimated_pickup_time: int
    driver_rating: Decimal
    driver_total_rides: int
    vehicle_number: str
    vehicle_model: str
    pricing: BidPricingBreakdown
    ai_score: Optional[Decimal] = None
    rank: Optional[int] = None
    status: BidStatus
    submitted_at: datetime
    expires_at: datetime
    accepted_at: Optional[datetime] = None
    complies_with_min_fare: bool = True
    complies_with_max_surge: bool = True
    complies_with_commission: bool = True
    message: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


class RankedBidSchema(BaseModel):
    """Bid with ranking scores"""
    bid: BidSchema
    price_score: float = Field(..., ge=0, le=100)
    rating_score: float = Field(..., ge=0, le=100)
    eta_score: float = Field(..., ge=0, le=100)
    vehicle_score: float = Field(..., ge=0, le=100)
    ml_score: Optional[float] = Field(None, ge=0, le=100)
    composite_score: float = Field(..., ge=0, le=100)
    final_score: float = Field(..., ge=0, le=100)


class BidRankingUpdateEvent(BaseModel):
    """WebSocket event for bid ranking updates"""
    type: str = "BID_RANKING_UPDATE"
    ride_request_id: str
    top_3_bids: List[Dict[str, Any]]
    total_bids: int
    countdown_seconds: int


class NewBidEvent(BaseModel):
    """WebSocket event for new bid notification"""
    type: str = "NEW_BID"
    bid_id: str
    ride_request_id: str
    driver_name: str
    driver_rating: Decimal
    driver_photo_url: str
    bid_amount: Decimal
    estimated_pickup_time: int
    vehicle_number: str
    vehicle_model: str
    rank: int
    total_bids: int


class DriverMatchedEvent(BaseModel):
    """WebSocket event when driver is matched"""
    type: str = "DRIVER_MATCHED"
    ride_request_id: str
    driver_id: str
    driver_name: str
    driver_rating: Decimal
    driver_phone: str
    driver_photo_url: str
    vehicle_number: str
    vehicle_model: str
    final_fare: Decimal
    eta_minutes: int


class NewRideRequestEvent(BaseModel):
    """WebSocket event for drivers about new ride request"""
    type: str = "NEW_RIDE_REQUEST"
    ride_request_id: str
    pickup_location: LocationSchema
    drop_location: LocationSchema
    distance_km: Decimal
    estimated_fare: Decimal
    estimated_duration_min: int
    vehicle_type: VehicleType
    bid_deadline: datetime
    countdown_seconds: int


class BidAcceptedEvent(BaseModel):
    """WebSocket event when driver's bid is accepted"""
    type: str = "BID_ACCEPTED"
    ride_request_id: str
    customer_name: str
    customer_rating: Decimal
    customer_phone: str
    customer_photo_url: str
    pickup_address: str
    drop_address: str
    final_fare: Decimal


class BidRejectedEvent(BaseModel):
    """WebSocket event when driver's bid is rejected"""
    type: str = "BID_REJECTED"
    ride_request_id: str
    reason: str
    your_rank: int
    total_bids: int


class ComplianceValidationResult(BaseModel):
    """Result of compliance validation"""
    is_compliant: bool
    violations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    checks_passed: Dict[str, bool] = Field(default_factory=dict)


class DriverWorkHoursValidation(BaseModel):
    """Driver work hours compliance check"""
    driver_id: str
    current_session_hours: Decimal
    last_break_hours: Optional[Decimal]
    is_compliant: bool
    can_accept_ride: bool
    reason: Optional[str] = None


class DriverInsuranceValidation(BaseModel):
    """Driver insurance compliance check"""
    driver_id: str
    has_health_insurance: bool
    has_term_insurance: bool
    health_coverage_amount: Decimal
    term_coverage_amount: Decimal
    coverage_expiry_date: datetime
    is_active: bool
    is_compliant: bool
    days_until_expiry: int


class WalletBalanceSchema(BaseModel):
    """Wallet balance information"""
    user_id: str
    user_type: str
    balance: Decimal
    blocked_amount: Decimal
    available_balance: Decimal
    wallet_limit: Decimal


class BlockWalletAmountSchema(BaseModel):
    """Schema for blocking wallet amount for a ride"""
    user_id: str
    ride_request_id: str
    amount: Decimal
    expires_in_seconds: int = 3600  # 1 hour default


class CommissionConfigSchema(BaseModel):
    """Commission configuration by state and vehicle type"""
    state_code: str
    vehicle_type: VehicleType
    commission_rate: Decimal = Field(..., ge=0, le=0.20)  # Max 20%
    base_fare_min: Decimal
    per_km_rate: Decimal
    per_minute_rate: Decimal
    surge_enabled: bool = True
    surge_multiplier_cap: Decimal = Field(default=Decimal("1.5"), le=Decimal("1.5"))


class SurgePricingSchema(BaseModel):
    """Dynamic surge pricing calculation"""
    zone_id: str
    current_demand: int
    available_drivers: int
    demand_supply_ratio: Decimal
    recommended_surge: Decimal
    capped_surge: Decimal  # After applying 1.5x cap
    is_surge_active: bool

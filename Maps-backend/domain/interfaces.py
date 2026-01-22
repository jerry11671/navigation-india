"""
Domain Interfaces - Abstract Base Classes for infrastructure independence.

All core business logic depends only on these interfaces, never on specific implementations.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from datetime import datetime

from domain.entities import (
    Ride, Bid, Payment, CancellationRecord, Location, RideStatus
)
from domain.registration_entities import (
    Passenger, Driver, Document
)
from domain.compliance_entities import ComplianceIssue
from domain.badge_entities import (
    DriverBadge, DocumentRecord, DriverComplianceStatus
)
from domain.offer_entities import (
    Offer, OfferRedemption, OfferMetrics
)
from domain.subscription_entities import Subscription


class IRepository(ABC):
    """Abstract repository interface for data persistence."""
    
    @abstractmethod
    def ping(self) -> bool:
        """Check if repository is available."""
        pass
    
    @abstractmethod
    def save_ride(self, ride: Ride) -> None:
        """Save ride to repository."""
        pass
    
    @abstractmethod
    def get_ride(self, ride_uuid: str) -> Optional[Ride]:
        """Get ride by UUID."""
        pass
    
    @abstractmethod
    def save_bid(self, bid: Bid) -> None:
        """Save bid to repository."""
        pass
    
    @abstractmethod
    def get_bid(self, ride_uuid: str, driver_id: str) -> Optional[Bid]:
        """Get bid by ride UUID and driver ID."""
        pass
    
    @abstractmethod
    def queue_push(self, queue_name: str, data: Dict[str, Any]) -> None:
        """Push data to queue."""
        pass
    
    @abstractmethod
    def queue_pop(self, queue_name: str, timeout: int = 1) -> Optional[Dict[str, Any]]:
        """Pop data from queue (blocking)."""
        pass
    
    @abstractmethod
    def set_key(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set key-value pair with optional TTL."""
        pass
    
    @abstractmethod
    def get_key(self, key: str) -> Optional[Any]:
        """Get value by key."""
        pass
    
    @abstractmethod
    def delete_key(self, key: str) -> None:
        """Delete key."""
        pass
    
    @abstractmethod
    def geo_add(self, key: str, lon: float, lat: float, member: str) -> None:
        """Add member to geospatial index."""
        pass
    
    @abstractmethod
    def geo_dist(self, key: str, member1: str, member2: str, unit: str = "km") -> Optional[float]:
        """Get distance between two geospatial members."""
        pass
    
    @abstractmethod
    def get_all_rides_with_bids(self) -> List[Ride]:
        """Get all rides with bids."""
        pass
    
    # Registration methods
    @abstractmethod
    def save_passenger(self, passenger: Passenger) -> None:
        """Save passenger to repository."""
        pass
    
    @abstractmethod
    def get_passenger(self, passenger_id: str) -> Optional[Passenger]:
        """Get passenger by ID."""
        pass
    
    @abstractmethod
    def save_driver(self, driver: Driver) -> None:
        """Save driver to repository."""
        pass
    
    @abstractmethod
    def get_driver(self, driver_id: str) -> Optional[Driver]:
        """Get driver by ID."""
        pass
    
    @abstractmethod
    def get_driver_by_phone(self, phone: str) -> Optional[Driver]:
        """Get driver by phone number."""
        pass
    
    @abstractmethod
    def get_all_drivers(self, status: Optional[str] = None) -> List[Driver]:
        """Get all drivers, optionally filtered by status."""
        pass
    
    @abstractmethod
    def save_compliance_issue(self, issue: ComplianceIssue) -> None:
        """Save compliance issue."""
        pass
    
    @abstractmethod
    def get_compliance_issues(self, driver_id: Optional[str] = None) -> List[ComplianceIssue]:
        """Get compliance issues, optionally filtered by driver."""
        pass
    
    # Offer management methods
    @abstractmethod
    def save_offer(self, offer: Offer) -> None:
        """Save offer to repository."""
        pass
    
    @abstractmethod
    def get_offer(self, offer_id: str) -> Optional[Offer]:
        """Get offer by ID."""
        pass
    
    @abstractmethod
    def get_all_offers(self, status: Optional[str] = None, target: Optional[str] = None) -> List[Offer]:
        """Get all offers, optionally filtered by status and target."""
        pass
    
    @abstractmethod
    def update_offer_status(self, offer_id: str, status: str) -> None:
        """Update offer status."""
        pass
    
    @abstractmethod
    def save_redemption(self, redemption: OfferRedemption) -> None:
        """Save offer redemption."""
        pass
    
    @abstractmethod
    def get_redemptions(self, offer_id: Optional[str] = None, user_id: Optional[str] = None) -> List[OfferRedemption]:
        """Get redemptions, optionally filtered by offer or user."""
        pass
    
    @abstractmethod
    def update_offer_metrics(self, offer_id: str, metrics: OfferMetrics) -> None:
        """Update offer metrics."""
        pass
    
    # Badge and compliance methods
    @abstractmethod
    def save_badge(self, driver_id: str, badge: DriverBadge) -> None:
        """Save driver badge to repository."""
        pass
    
    @abstractmethod
    def get_badge(self, driver_id: str) -> Optional[DriverBadge]:
        """Get driver badge by driver ID."""
        pass
    
    @abstractmethod
    def save_document(self, driver_id: str, document: DocumentRecord) -> None:
        """Save document record with expiry tracking."""
        pass
    
    @abstractmethod
    def get_driver_documents(self, driver_id: str) -> List[DocumentRecord]:
        """Get all documents for a driver."""
        pass
    
    @abstractmethod
    def update_driver_compliance_status(self, driver_id: str, status: DriverComplianceStatus) -> None:
        """Update driver compliance status."""
        pass
    
    @abstractmethod
    def get_driver_compliance_status(self, driver_id: str) -> Optional[DriverComplianceStatus]:
        """Get driver compliance status."""
        pass
    
    # Subscription methods
    @abstractmethod
    def save_subscription(self, subscription: Subscription) -> None:
        """Save subscription to repository."""
        pass
    
    @abstractmethod
    def get_subscription(self, passenger_id: str) -> Optional[Subscription]:
        """Get subscription by passenger ID."""
        pass


class IPaymentProcessor(ABC):
    """Abstract payment processor interface."""
    
    @abstractmethod
    def create_payment_link(
        self,
        amount: float,
        currency: str,
        customer_info: Dict[str, Any],
        description: str
    ) -> Dict[str, Any]:
        """Create payment link."""
        pass
    
    @abstractmethod
    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        """Verify webhook signature."""
        pass
    
    @abstractmethod
    def void_order(self, order_id: str) -> Dict[str, Any]:
        """Void/cancel order."""
        pass
    
    @abstractmethod
    def create_route(
        self,
        amount: float,
        splits: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create payment route for split payments."""
        pass


class IStorageAdapter(ABC):
    """Abstract storage adapter interface for file storage."""
    
    @abstractmethod
    def save_file(self, file_path: str, content: bytes) -> str:
        """Save file and return URL or path."""
        pass
    
    @abstractmethod
    def get_file(self, file_path: str) -> Optional[bytes]:
        """Get file content."""
        pass
    
    @abstractmethod
    def delete_file(self, file_path: str) -> bool:
        """Delete file."""
        pass
    
    @abstractmethod
    def file_exists(self, file_path: str) -> bool:
        """Check if file exists."""
        pass
    
    @abstractmethod
    def ping(self) -> bool:
        """Check if storage is available."""
        pass


class IGeospatialService(ABC):
    """Abstract geospatial service interface for routing and distance calculations."""
    
    @abstractmethod
    def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """Calculate distance between two points in kilometers."""
        pass
    
    @abstractmethod
    def calculate_route(
        self,
        origin: Location,
        destination: Location
    ) -> Dict[str, Any]:
        """Calculate route between origin and destination."""
        pass
    
    @abstractmethod
    def ping(self) -> bool:
        """Check if geospatial service is available."""
        pass


class IInvoiceService(ABC):
    """Abstract invoice service interface."""
    
    @abstractmethod
    def create_invoice(
        self,
        customer_id: str,
        items: List[Dict[str, Any]],
        amount: float,
        currency: str
    ) -> Dict[str, Any]:
        """Create invoice."""
        pass
    
    @abstractmethod
    def get_invoice(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        """Get invoice by ID."""
        pass
    
    @abstractmethod
    def ping(self) -> bool:
        """Check if invoice service is available."""
        pass


class ILogger(ABC):
    """Abstract logger interface."""
    
    @abstractmethod
    def info(self, message: str) -> None:
        """Log info message."""
        pass
    
    @abstractmethod
    def warning(self, message: str) -> None:
        """Log warning message."""
        pass
    
    @abstractmethod
    def error(self, message: str) -> None:
        """Log error message."""
        pass
    
    @abstractmethod
    def critical(self, message: str) -> None:
        """Log critical message."""
        pass


class IOTPService(ABC):
    """Abstract OTP service interface."""
    
    @abstractmethod
    def send_otp(self, phone: str) -> str:
        """Send OTP and return OTP code (for testing)."""
        pass
    
    @abstractmethod
    def verify_otp(self, phone: str, code: str) -> bool:
        """Verify OTP code."""
        pass


class ICacheProvider(ABC):
    """Abstract cache provider interface for distributed caching."""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        pass
    
    @abstractmethod
    async def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter atomically."""
        pass
    
    @abstractmethod
    async def execute_lua(self, script: str, keys: List[str], args: List[Any]) -> Any:
        """Execute Lua script atomically (if supported)."""
        pass
    
    @abstractmethod
    async def ping(self) -> bool:
        """Check cache provider health."""
        pass
    
    @abstractmethod
    def get_connection_pool_size(self) -> int:
        """Get connection pool size."""
        pass


class IGeoEngine(ABC):
    """Abstract geospatial engine interface."""
    
    @abstractmethod
    async def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """Calculate distance between two points in kilometers."""
        pass
    
    @abstractmethod
    async def calculate_route(
        self,
        origin: Location,
        destination: Location
    ) -> Dict[str, Any]:
        """Calculate route between origin and destination."""
        pass
    
    @abstractmethod
    async def ping(self) -> bool:
        """Check geospatial engine health."""
        pass
    
    @abstractmethod
    async def get_latency(self) -> float:
        """Get current latency in milliseconds."""
        pass

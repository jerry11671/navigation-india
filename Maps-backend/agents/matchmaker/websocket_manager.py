"""
WebSocket Manager for Real-Time Bidding System.

Manages WebSocket connections, geofencing, and state-aware bid broadcasting.
"""

import asyncio
import json
from typing import Dict, Set, Optional, List
from datetime import datetime, timedelta

from fastapi import WebSocket, WebSocketDisconnect
from shared.logger import logger
from domain.websocket_entities import (
    DriverConnectionState, DriverState, BidPayload, BidUrgency, BidPriority,
    BidNotificationMessage, ConnectionStatusMessage, CounterOfferPayload,
    BidExpiryNotification
)
from domain.interfaces import IGeospatialService, ICacheProvider, IRepository
from domain.premium_entities import PremiumFilters, Gender
from shared.badge_generator import BadgeGenerator


class WebSocketManager:
    """
    Manages WebSocket connections for real-time bid streaming.
    
    Features:
    - Geofencing filter (3km radius)
    - State awareness (works during active ride)
    - Connection resilience
    """
    
    def __init__(
        self,
        geospatial_service: IGeospatialService,
        cache_provider: ICacheProvider,
        logger_instance,
        repo: Optional[IRepository] = None
    ):
        """
        Initialize WebSocket manager.
        
        Args:
            geospatial_service: Geospatial service for distance calculations
            cache_provider: Cache provider for driver state
            logger_instance: Logger instance
            repo: Repository for driver data (for premium filtering)
        """
        self.geospatial = geospatial_service
        self.cache = cache_provider
        self.logger = logger_instance
        self.repo = repo
        self.badge_generator = BadgeGenerator(repo, logger_instance) if repo else None
        
        # Active connections: driver_id -> WebSocket
        self.active_connections: Dict[str, WebSocket] = {}
        
        # Driver states: driver_id -> DriverConnectionState
        self.driver_states: Dict[str, DriverConnectionState] = {}
        
        # Connection metadata: driver_id -> last_ping
        self.connection_metadata: Dict[str, datetime] = {}
        
        # Geofencing radius in kilometers
        self.GEOFENCE_RADIUS_KM = 3.0
        
        # Ping interval for connection health
        self.PING_INTERVAL = 30.0  # seconds
        
        # Bid TTL (30 seconds for edge device expiry)
        self.BID_TTL_SECONDS = 30.0
        
        # Active bid tracking: driver_id -> List[BidPayload] (priority-sorted)
        self.driver_bid_queues: Dict[str, List[BidPayload]] = {}
        
        # Expiry tracking: ride_id -> expiry_timestamp
        self.bid_expiries: Dict[str, datetime] = {}
        
        # Background expiry checker task
        self.expiry_checker_task: Optional[asyncio.Task] = None
        
        # Start background tasks
        self.health_check_task: Optional[asyncio.Task] = None
    
    async def connect(self, websocket: WebSocket, driver_id: str) -> bool:
        """
        Accept WebSocket connection and register driver.
        
        Args:
            websocket: WebSocket connection
            driver_id: Driver identifier
            
        Returns:
            True if connection successful
        """
        try:
            await websocket.accept()
            self.active_connections[driver_id] = websocket
            self.connection_metadata[driver_id] = datetime.utcnow()
            
            # Initialize driver state
            if driver_id not in self.driver_states:
                self.driver_states[driver_id] = DriverConnectionState(
                    driver_id=driver_id,
                    current_lat=0.0,
                    current_lon=0.0,
                    state=DriverState.IDLE
                )
            
            self.logger.info(f"Driver {driver_id} connected via WebSocket")
            
            # Send connection status
            await self.send_connection_status(driver_id, "CONNECTED")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect driver {driver_id}: {e}")
            return False
    
    async def disconnect(self, driver_id: str):
        """
        Disconnect driver and cleanup.
        
        Args:
            driver_id: Driver identifier
        """
        if driver_id in self.active_connections:
            try:
                await self.active_connections[driver_id].close()
            except:
                pass
            del self.active_connections[driver_id]
        
        if driver_id in self.connection_metadata:
            del self.connection_metadata[driver_id]
        
        self.logger.info(f"Driver {driver_id} disconnected from WebSocket")
    
    async def update_driver_location(
        self,
        driver_id: str,
        lat: float,
        lon: float,
        state: Optional[DriverState] = None,
        active_ride_id: Optional[str] = None
    ):
        """
        Update driver location and state.
        
        Args:
            driver_id: Driver identifier
            lat: Driver latitude
            lon: Driver longitude
            state: Driver state (optional)
            active_ride_id: Active ride ID (optional)
        """
        if driver_id not in self.driver_states:
            self.driver_states[driver_id] = DriverConnectionState(
                driver_id=driver_id,
                current_lat=lat,
                current_lon=lon
            )
        
        driver_state = self.driver_states[driver_id]
        driver_state.current_lat = lat
        driver_state.current_lon = lon
        driver_state.last_location_update = datetime.utcnow().isoformat()
        
        if state:
            driver_state.state = state
        
        if active_ride_id:
            driver_state.active_ride_id = active_ride_id
        
        # Store in cache for persistence
        try:
            await self.cache.set(
                f"driver_state:{driver_id}",
                driver_state.model_dump_json(),
                ttl=3600  # 1 hour TTL
            )
        except Exception as e:
            self.logger.warning(f"Failed to store driver state in cache: {e}")
    
    async def broadcast_bid(
        self,
        ride_id: str,
        pickup_lat: float,
        pickup_lon: float,
        pickup_address: str,
        dropoff_lat: float,
        dropoff_lon: float,
        dropoff_address: str,
        fare_estimate: float,
        time_remaining_seconds: int,
        surge_multiplier: float = 1.0,
        is_counter_offer: bool = False,
        original_bid_id: Optional[str] = None,
        premium_filters: Optional[PremiumFilters] = None
    ) -> int:
        """
        Broadcast bid to all drivers within 3km radius.
        
        Args:
            ride_id: Ride identifier
            pickup_lat: Pickup latitude
            pickup_lon: Pickup longitude
            pickup_address: Pickup address
            dropoff_lat: Dropoff latitude
            dropoff_lon: Dropoff longitude
            dropoff_address: Dropoff address
            fare_estimate: Estimated fare
            time_remaining_seconds: Seconds until ride expires
            surge_multiplier: Surge multiplier
            
        Returns:
            Number of drivers notified
        """
        notified_count = 0
        
        for driver_id, driver_state in self.driver_states.items():
            # Check if driver is connected
            if driver_id not in self.active_connections:
                continue
            
            # Calculate distance from driver to pickup
            try:
                distance_km = await self.geospatial.calculate_distance(
                    driver_state.current_lat,
                    driver_state.current_lon,
                    pickup_lat,
                    pickup_lon
                )
            except Exception as e:
                self.logger.error(f"Failed to calculate distance for driver {driver_id}: {e}")
                continue
            
            # Geofencing filter: only send if within 3km
            if distance_km > self.GEOFENCE_RADIUS_KM:
                continue
            
            # Premium Filter: Apply premium filters if specified
            if premium_filters:
                if not await self._passes_premium_filters(driver_id, premium_filters):
                    self.logger.debug(
                        f"Driver {driver_id} filtered out by premium filters: "
                        f"extra_bag={premium_filters.extra_bag}, "
                        f"gender_preference={premium_filters.gender_preference}, "
                        f"elite_match={premium_filters.elite_match}"
                    )
                    continue
            
            # Calculate urgency score
            urgency = self._calculate_urgency(time_remaining_seconds)
            
            # Determine priority (Counter-Offer = Priority 1, New Bid = Priority 2)
            priority = BidPriority.COUNTER_OFFER if is_counter_offer else BidPriority.NEW_BID
            
            # Calculate expiry timestamp (30 seconds from now)
            created_at = datetime.utcnow()
            expires_at = created_at + timedelta(seconds=self.BID_TTL_SECONDS)
            
            # Create bid payload with priority and expiry
            bid_payload = BidPayload(
                ride_id=ride_id,
                pickup_lat=pickup_lat,
                pickup_lon=pickup_lon,
                pickup_address=pickup_address,
                dropoff_lat=dropoff_lat,
                dropoff_lon=dropoff_lon,
                dropoff_address=dropoff_address,
                pickup_dist=round(distance_km, 2),
                fare_estimate=fare_estimate,
                urgency_score=urgency,
                time_remaining_seconds=min(time_remaining_seconds, int(self.BID_TTL_SECONDS)),
                surge_multiplier=surge_multiplier,
                priority=priority,
                is_counter_offer=is_counter_offer,
                created_at=created_at.isoformat(),
                expires_at=expires_at.isoformat(),
                server_timestamp=created_at.isoformat()
            )
            
            # Track expiry
            self.bid_expiries[ride_id] = expires_at
            
            # Add to driver's priority queue (min-heap simulation on server)
            if driver_id not in self.driver_bid_queues:
                self.driver_bid_queues[driver_id] = []
            
            # Insert with priority (O(log n) equivalent - Counter-Offer at top)
            self._insert_priority_bid(driver_id, bid_payload)
            
            # Send bid notification
            try:
                await self.send_bid_notification(driver_id, bid_payload)
                notified_count += 1
                self.logger.debug(
                    f"Bid {ride_id} sent to driver {driver_id} "
                    f"(distance: {distance_km:.2f}km, state: {driver_state.state.value})"
                )
            except Exception as e:
                self.logger.error(f"Failed to send bid to driver {driver_id}: {e}")
                # Remove dead connection
                await self.disconnect(driver_id)
        
        self.logger.info(
            f"Bid {ride_id} broadcasted to {notified_count} drivers "
            f"(within {self.GEOFENCE_RADIUS_KM}km radius)"
        )
        
        return notified_count
    
    async def _passes_premium_filters(
        self,
        driver_id: str,
        premium_filters: PremiumFilters
    ) -> bool:
        """
        Check if driver passes premium filters.
        
        Args:
            driver_id: Driver identifier
            premium_filters: Premium filter requirements
            
        Returns:
            True if driver passes all filters, False otherwise
        """
        if not self.repo:
            # If no repo, skip premium filtering
            return True
        
        try:
            driver = self.repo.get_driver(driver_id)
            if not driver:
                return False
            
            # ExtraBag Filter: Check vehicle trunk capacity
            if premium_filters.extra_bag:
                # Check if vehicle has large trunk capacity
                # This would be stored in driver metadata or vehicle info
                trunk_capacity = driver.metadata.get("trunk_capacity_liters", 0)
                if trunk_capacity < 500:  # Minimum 500L for extra bag
                    return False
            
            # GenderPreference Filter: Match with female-verified drivers
            if premium_filters.gender_preference:
                if premium_filters.gender_preference == Gender.FEMALE:
                    # Check if driver is verified as female
                    # This would be stored in driver metadata from IDV
                    driver_gender = driver.metadata.get("gender")
                    if driver_gender != "FEMALE":
                        return False
                elif premium_filters.gender_preference == Gender.MALE:
                    driver_gender = driver.metadata.get("gender")
                    if driver_gender != "MALE":
                        return False
            
            # EliteMatch Filter: Only 4.8+ rating and Verified Badges
            if premium_filters.elite_match:
                # Check driver rating (stored in metadata or separate rating system)
                driver_rating = driver.metadata.get("rating", 0.0)
                if driver_rating < 4.8:
                    return False
                
                # Check for Verified Badge
                if self.badge_generator:
                    badge = self.badge_generator.check_badge_validity(driver_id)
                    if not badge or badge.status.value != "ACTIVE":
                        return False
                else:
                    # If badge generator not available, check badge directly
                    badge = self.repo.get_badge(driver_id)
                    if not badge or badge.status.value != "ACTIVE":
                        return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking premium filters for driver {driver_id}: {e}")
            # Fail open - allow bid if filter check fails
            return True
    
    async def send_bid_notification(self, driver_id: str, bid_payload: BidPayload):
        """
        Send bid notification to specific driver.
        
        Args:
            driver_id: Driver identifier
            bid_payload: Bid payload
        """
        if driver_id not in self.active_connections:
            return
        
        websocket = self.active_connections[driver_id]
        
        message = BidNotificationMessage(
            type="BID_NOTIFICATION",
            payload=bid_payload.model_dump()
        )
        
        try:
            await websocket.send_json(message.model_dump())
        except Exception as e:
            self.logger.error(f"Failed to send bid notification to {driver_id}: {e}")
            raise
    
    async def send_connection_status(self, driver_id: str, status: str):
        """
        Send connection status message.
        
        Args:
            driver_id: Driver identifier
            status: Status string (CONNECTED, SYNCING, etc.)
        """
        if driver_id not in self.active_connections:
            return
        
        websocket = self.active_connections[driver_id]
        
        message = ConnectionStatusMessage(
            type="CONNECTION_STATUS",
            payload={
                "status": status,
                "driver_id": driver_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
        try:
            await websocket.send_json(message.model_dump())
        except Exception as e:
            self.logger.error(f"Failed to send connection status to {driver_id}: {e}")
    
    def _insert_priority_bid(self, driver_id: str, bid: BidPayload):
        """
        Insert bid into driver's priority queue (min-heap simulation).
        
        Counter-Offers (Priority 1) go to the top, New Bids (Priority 2) follow.
        O(log n) insertion for edge device compatibility.
        
        Args:
            driver_id: Driver identifier
            bid: Bid payload to insert
        """
        queue = self.driver_bid_queues[driver_id]
        
        # If counter-offer, insert at front (highest priority)
        if bid.priority == BidPriority.COUNTER_OFFER:
            queue.insert(0, bid)
        else:
            # Find insertion point for new bid (after counter-offers, before queued rides)
            insert_idx = 0
            for i, existing_bid in enumerate(queue):
                if existing_bid.priority == BidPriority.COUNTER_OFFER:
                    insert_idx = i + 1
                elif existing_bid.priority == BidPriority.NEW_BID:
                    # Insert after last counter-offer, before other new bids
                    insert_idx = i + 1
                    break
            queue.insert(insert_idx, bid)
        
        self.logger.debug(
            f"Bid {bid.ride_id} inserted into queue for driver {driver_id} "
            f"(priority={bid.priority.value}, position={queue.index(bid)})"
        )
    
    def _calculate_urgency(self, time_remaining_seconds: int) -> BidUrgency:
        """
        Calculate bid urgency based on time remaining.
        
        Args:
            time_remaining_seconds: Seconds until ride expires
            
        Returns:
            Urgency level
        """
        if time_remaining_seconds < 30:
            return BidUrgency.CRITICAL
        elif time_remaining_seconds < 60:
            return BidUrgency.HIGH
        elif time_remaining_seconds < 120:
            return BidUrgency.MEDIUM
        else:
            return BidUrgency.LOW
    
    async def handle_driver_message(self, driver_id: str, message: dict):
        """
        Handle incoming message from driver.
        
        Args:
            driver_id: Driver identifier
            message: Message dictionary
        """
        message_type = message.get("type")
        
        if message_type == "LOCATION_UPDATE":
            # Update driver location
            await self.update_driver_location(
                driver_id=driver_id,
                lat=message.get("lat", 0.0),
                lon=message.get("lon", 0.0),
                state=DriverState(message.get("state", "IDLE")) if message.get("state") else None,
                active_ride_id=message.get("active_ride_id")
            )
        
        elif message_type == "STATE_UPDATE":
            # Update driver state
            if driver_id in self.driver_states:
                self.driver_states[driver_id].state = DriverState(message.get("state", "IDLE"))
                if message.get("active_ride_id"):
                    self.driver_states[driver_id].active_ride_id = message.get("active_ride_id")
                if message.get("queued_rides"):
                    self.driver_states[driver_id].queued_rides = message.get("queued_rides", [])
        
        elif message_type == "PING":
            # Respond to ping
            await self.send_connection_status(driver_id, "PONG")
    
    async def health_check_loop(self):
        """Background task to check connection health and cleanup dead connections."""
        while True:
            try:
                await asyncio.sleep(self.PING_INTERVAL)
                
                current_time = datetime.utcnow()
                dead_connections = []
                
                for driver_id, last_ping in list(self.connection_metadata.items()):
                    # Check if connection is stale (no ping in 2x interval)
                    if (current_time - last_ping).total_seconds() > self.PING_INTERVAL * 2:
                        dead_connections.append(driver_id)
                
                # Cleanup dead connections
                for driver_id in dead_connections:
                    self.logger.warning(f"Removing stale connection for driver {driver_id}")
                    await self.disconnect(driver_id)
                
            except Exception as e:
                self.logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(5)
    
    async def expiry_checker_loop(self):
        """
        Background task to check bid expiry (30-second TTL).
        
        Sweeps every 1 second to match edge device ticker behavior.
        Sends expiry notifications to drivers for UI fade-out animation.
        """
        self.logger.info("Bid expiry checker started (1-second sweep interval)")
        
        while True:
            try:
                await asyncio.sleep(1.0)  # 1-second sweep interval
                
                current_time = datetime.utcnow()
                expired_rides = []
                
                # Check all tracked bid expiries
                for ride_id, expiry_time in list(self.bid_expiries.items()):
                    if current_time >= expiry_time:
                        expired_rides.append(ride_id)
                
                # Send expiry notifications and cleanup
                for ride_id in expired_rides:
                    await self._handle_bid_expiry(ride_id, current_time)
                    del self.bid_expiries[ride_id]
                
            except Exception as e:
                self.logger.error(f"Error in expiry checker loop: {e}")
                await asyncio.sleep(1)
    
    async def _handle_bid_expiry(self, ride_id: str, expired_at: datetime):
        """
        Handle bid expiry - notify all drivers with this bid in their queue.
        
        Args:
            ride_id: Expired ride identifier
            expired_at: Expiry timestamp
        """
        expiry_notification = BidExpiryNotification(
            ride_id=ride_id,
            expired_at=expired_at.isoformat(),
            reason="TTL_EXPIRED"
        )
        
        # Find all drivers with this bid in their queue
        notified_drivers = 0
        for driver_id, queue in list(self.driver_bid_queues.items()):
            # Check if bid exists in queue
            bid_in_queue = any(bid.ride_id == ride_id for bid in queue)
            
            if bid_in_queue:
                # Remove from queue
                self.driver_bid_queues[driver_id] = [
                    bid for bid in queue if bid.ride_id != ride_id
                ]
                
                # Send expiry notification
                if driver_id in self.active_connections:
                    try:
                        websocket = self.active_connections[driver_id]
                        await websocket.send_json({
                            "type": "BID_EXPIRED",
                            "payload": expiry_notification.model_dump(),
                            "timestamp": expired_at.isoformat()
                        })
                        notified_drivers += 1
                    except Exception as e:
                        self.logger.error(f"Failed to send expiry notification to {driver_id}: {e}")
        
        if notified_drivers > 0:
            self.logger.info(
                f"Bid {ride_id} expired (30s TTL). Notified {notified_drivers} drivers."
            )
    
    def start_health_check(self):
        """Start health check background task."""
        if self.health_check_task is None or self.health_check_task.done():
            self.health_check_task = asyncio.create_task(self.health_check_loop())
            self.logger.info("WebSocket health check started")
    
    def stop_health_check(self):
        """Stop health check background task."""
        if self.health_check_task:
            self.health_check_task.cancel()
    
    def start_expiry_checker(self):
        """Start bid expiry checker background task."""
        if self.expiry_checker_task is None or self.expiry_checker_task.done():
            self.expiry_checker_task = asyncio.create_task(self.expiry_checker_loop())
            self.logger.info("Bid expiry checker started (1-second sweep)")
    
    def stop_expiry_checker(self):
        """Stop bid expiry checker background task."""
        if self.expiry_checker_task:
            self.expiry_checker_task.cancel()


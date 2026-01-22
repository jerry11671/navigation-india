"""
PostgreSQL Repository Adapter.

Self-hosted PostgreSQL database implementation.
"""

import json
from typing import Dict, List, Optional, Any
from datetime import datetime

try:
    import asyncpg
except ImportError:  # pragma: no cover
    asyncpg = None

from domain.interfaces import IRepository
from domain.entities import Ride, Bid, Location, RideStatus
from domain.registration_entities import Passenger, Driver
from domain.compliance_entities import ComplianceIssue
from domain.offer_entities import Offer, OfferRedemption, OfferMetrics


class PostgresRepository(IRepository):
    """
    PostgreSQL implementation of IRepository.
    
    Uses self-hosted PostgreSQL for data persistence.
    """
    
    def __init__(self, database_url: str):
        """
        Initialize PostgreSQL repository.
        
        Args:
            database_url: PostgreSQL connection URL
        """
        if asyncpg is None:
            raise ImportError("asyncpg missing. Install 'asyncpg' to use PostgresRepository.")
        self.database_url = database_url
        self.pool: Optional[asyncpg.Pool] = None
    
    async def _get_pool(self) -> asyncpg.Pool:
        """Get or create connection pool."""
        if self.pool is None:
            self.pool = await asyncpg.create_pool(self.database_url)
        return self.pool
    
    def ping(self) -> bool:
        """Check if PostgreSQL is available."""
        try:
            import asyncio
            pool = asyncio.run(self._get_pool())
            asyncio.run(pool.fetchval("SELECT 1"))
            return True
        except:
            return False
    
    async def save_ride(self, ride: Ride) -> None:
        """Save ride to PostgreSQL."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO rides (uuid, pickup_lat, pickup_lon, dropoff_lat, dropoff_lon, 
                                 price, status, created_at, updated_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                ON CONFLICT (uuid) DO UPDATE SET
                    price = EXCLUDED.price,
                    status = EXCLUDED.status,
                    updated_at = EXCLUDED.updated_at
                """,
                ride.uuid,
                ride.pickup.lat, ride.pickup.lon,
                ride.dropoff.lat, ride.dropoff.lon,
                ride.price,
                ride.status.value,
                ride.created_at,
                datetime.utcnow().isoformat()
            )
    
    async def get_ride(self, ride_uuid: str) -> Optional[Ride]:
        """Get ride by UUID."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM rides WHERE uuid = $1",
                ride_uuid
            )
            if not row:
                return None
            
            return Ride(
                uuid=row["uuid"],
                pickup=Location(lat=row["pickup_lat"], lon=row["pickup_lon"]),
                dropoff=Location(lat=row["dropoff_lat"], lon=row["dropoff_lon"]),
                price=row["price"],
                status=RideStatus(row["status"]),
                created_at=row["created_at"]
            )
    
    # Implement other methods similarly...
    # For brevity, showing key methods
    
    def save_bid(self, bid: Bid) -> None:
        """Save bid (async wrapper)."""
        import asyncio
        asyncio.run(self._save_bid_async(bid))
    
    async def _save_bid_async(self, bid: Bid) -> None:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO bids (ride_uuid, driver_id, driver_lat, driver_lon, 
                                bid_price, estimated_arrival, created_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                ON CONFLICT (ride_uuid, driver_id) DO UPDATE SET
                    bid_price = EXCLUDED.bid_price,
                    estimated_arrival = EXCLUDED.estimated_arrival
                """,
                bid.ride_uuid, bid.driver_id,
                bid.driver_location.lat, bid.driver_location.lon,
                bid.bid_price, bid.estimated_arrival,
                bid.created_at
            )
    
    def get_bid(self, ride_uuid: str, driver_id: str) -> Optional[Bid]:
        """Get bid (async wrapper)."""
        import asyncio
        return asyncio.run(self._get_bid_async(ride_uuid, driver_id))
    
    async def _get_bid_async(self, ride_uuid: str, driver_id: str) -> Optional[Bid]:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM bids WHERE ride_uuid = $1 AND driver_id = $2",
                ride_uuid, driver_id
            )
            if not row:
                return None
            
            return Bid(
                ride_uuid=row["ride_uuid"],
                driver_id=row["driver_id"],
                driver_location=Location(lat=row["driver_lat"], lon=row["driver_lon"]),
                bid_price=row["bid_price"],
                estimated_arrival=row["estimated_arrival"],
                created_at=row["created_at"]
            )
    
    # Queue operations using PostgreSQL LISTEN/NOTIFY or a queue table
    def queue_push(self, queue_name: str, data: Dict[str, Any]) -> None:
        """Push to queue (using queue table)."""
        import asyncio
        asyncio.run(self._queue_push_async(queue_name, data))
    
    async def _queue_push_async(self, queue_name: str, data: Dict[str, Any]) -> None:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO queues (queue_name, data, created_at)
                VALUES ($1, $2, $3)
                """,
                queue_name, json.dumps(data), datetime.utcnow().isoformat()
            )
    
    def queue_pop(self, queue_name: str, timeout: int = 1) -> Optional[Dict[str, Any]]:
        """Pop from queue (using queue table)."""
        import asyncio
        return asyncio.run(self._queue_pop_async(queue_name, timeout))
    
    async def _queue_pop_async(self, queue_name: str, timeout: int = 1) -> Optional[Dict[str, Any]]:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                DELETE FROM queues
                WHERE queue_name = $1 AND processed = false
                ORDER BY created_at ASC
                LIMIT 1
                RETURNING data
                """,
                queue_name
            )
            if row:
                return json.loads(row["data"])
            return None
    
    # Stub implementations for other methods
    def set_key(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set key-value (using key_value table)."""
        import asyncio
        asyncio.run(self._set_key_async(key, value, ttl))
    
    async def _set_key_async(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        pool = await self._get_pool()
        expires_at = None
        if ttl:
            expires_at = datetime.utcnow().timestamp() + ttl
        
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO key_value (key, value, expires_at)
                VALUES ($1, $2, $3)
                ON CONFLICT (key) DO UPDATE SET
                    value = EXCLUDED.value,
                    expires_at = EXCLUDED.expires_at
                """,
                key, json.dumps(value), expires_at
            )
    
    def get_key(self, key: str) -> Optional[Any]:
        """Get key-value."""
        import asyncio
        return asyncio.run(self._get_key_async(key))
    
    async def _get_key_async(self, key: str) -> Optional[Any]:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT value, expires_at FROM key_value
                WHERE key = $1 AND (expires_at IS NULL OR expires_at > NOW())
                """,
                key
            )
            if row:
                return json.loads(row["value"])
            return None
    
    def delete_key(self, key: str) -> None:
        """Delete key."""
        import asyncio
        asyncio.run(self._delete_key_async(key))
    
    async def _delete_key_async(self, key: str) -> None:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.execute("DELETE FROM key_value WHERE key = $1", key)
    
    # Geo operations using PostGIS extension
    def geo_add(self, key: str, lon: float, lat: float, member: str) -> None:
        """Add to geospatial index (using PostGIS)."""
        import asyncio
        asyncio.run(self._geo_add_async(key, lon, lat, member))
    
    async def _geo_add_async(self, key: str, lon: float, lat: float, member: str) -> None:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO geo_index (geo_key, member, location)
                VALUES ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326))
                ON CONFLICT (geo_key, member) DO UPDATE SET
                    location = EXCLUDED.location
                """,
                key, member, lon, lat
            )
    
    def geo_dist(self, key: str, member1: str, member2: str, unit: str = "km") -> Optional[float]:
        """Get distance (using PostGIS)."""
        import asyncio
        return asyncio.run(self._geo_dist_async(key, member1, member2, unit))
    
    async def _geo_dist_async(self, key: str, member1: str, member2: str, unit: str = "km") -> Optional[float]:
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT ST_Distance(
                    (SELECT location FROM geo_index WHERE geo_key = $1 AND member = $2),
                    (SELECT location FROM geo_index WHERE geo_key = $1 AND member = $3)
                ) * 111.0 as distance_km
                """,
                key, member1, member2
            )
            if row:
                return row["distance_km"]
            return None
    
    # Stub implementations for remaining methods
    def get_all_rides_with_bids(self) -> List[Ride]:
        """Get all rides with bids."""
        return []
    
    def save_passenger(self, passenger: Passenger) -> None:
        """Save passenger."""
        pass
    
    def get_passenger(self, passenger_id: str) -> Optional[Passenger]:
        """Get passenger."""
        return None
    
    def save_driver(self, driver: Driver) -> None:
        """Save driver."""
        pass
    
    def get_driver(self, driver_id: str) -> Optional[Driver]:
        """Get driver."""
        return None
    
    def get_driver_by_phone(self, phone: str) -> Optional[Driver]:
        """Get driver by phone."""
        return None
    
    def get_all_drivers(self, status: Optional[str] = None) -> List[Driver]:
        """Get all drivers."""
        return []
    
    def save_compliance_issue(self, issue: ComplianceIssue) -> None:
        """Save compliance issue."""
        pass
    
    def get_compliance_issues(self, driver_id: Optional[str] = None) -> List[ComplianceIssue]:
        """Get compliance issues."""
        return []
    
    def save_offer(self, offer: Offer) -> None:
        """Save offer."""
        pass
    
    def get_offer(self, offer_id: str) -> Optional[Offer]:
        """Get offer."""
        return None
    
    def get_all_offers(self, status: Optional[str] = None, target: Optional[str] = None) -> List[Offer]:
        """Get all offers."""
        return []
    
    def update_offer_status(self, offer_id: str, status: str) -> None:
        """Update offer status."""
        pass
    
    def save_redemption(self, redemption: OfferRedemption) -> None:
        """Save redemption."""
        pass
    
    def get_redemptions(self, offer_id: Optional[str] = None, user_id: Optional[str] = None) -> List[OfferRedemption]:
        """Get redemptions."""
        return []
    
    def update_offer_metrics(self, offer_id: str, metrics: OfferMetrics) -> None:
        """Update offer metrics."""
        pass


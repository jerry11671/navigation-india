"""
Redis Repository Adapter - Implements IRepository using Redis.
"""

import json
import os
from typing import Optional, List, Dict, Any
from datetime import datetime

from redis import Redis, ConnectionPool
from redis.exceptions import RedisError

from domain.interfaces import IRepository
from domain.entities import Ride, Bid, Payment
from domain.registration_entities import Passenger, Driver
from domain.compliance_entities import ComplianceIssue
from domain.badge_entities import DriverBadge, DocumentRecord, DriverComplianceStatus
from domain.offer_entities import Offer, OfferRedemption
from domain.subscription_entities import Subscription
from shared.logger import logger


class RedisRepository(IRepository):
    """Redis implementation of IRepository."""
    
    def __init__(self, service_name: str = "unknown"):
        self.service_name = service_name
        self._pool = None
        self._client = None
        self._initialize()
        logger.info(f"Initialized [RedisRepository] for [{service_name}]")
    
    def _initialize(self):
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        redis_username = os.getenv("REDIS_USERNAME")
        redis_password = os.getenv("REDIS_PASSWORD")
        
        self._pool = ConnectionPool(
            host=redis_host,
            port=redis_port,
            username=redis_username,
            password=redis_password,
            decode_responses=True,
            max_connections=50
        )
        self._client = Redis(connection_pool=self._pool)

    # ---------------------------------------------------------
    # Core Ride Methods
    # ---------------------------------------------------------
    def save_ride(self, ride: Ride) -> bool:
        try:
            ride_key = f"ride:{ride.uuid}"
            ride_data = ride.to_dict()
            redis_data = {k: json.dumps(v) if isinstance(v, dict) else str(v) for k, v in ride_data.items()}
            self._client.hset(ride_key, mapping=redis_data)
            return True
        except RedisError as e:
            logger.error(f"Redis error saving ride {ride.uuid}: {e}")
            return False
    
    def get_ride(self, ride_uuid: str) -> Optional[Ride]:
        try:
            ride_data = self._client.hgetall(f"ride:{ride_uuid}")
            if not ride_data: return None
            parsed = {}
            for k, v in ride_data.items():
                if k in ["pickup", "dropoff", "metadata"]:
                    try: parsed[k] = json.loads(v)
                    except: parsed[k] = {}
                else: parsed[k] = v
            return Ride.from_dict(parsed)
        except Exception as e:
            logger.error(f"Error getting ride {ride_uuid}: {e}")
            return None
    
    def update_ride_status(self, ride_uuid: str, status: str) -> bool:
        try:
            self._client.hset(f"ride:{ride_uuid}", "status", status)
            self._client.hset(f"ride:{ride_uuid}", "updated_at", datetime.utcnow().isoformat())
            return True
        except RedisError: return False

    def get_all_rides_with_bids(self) -> List[Dict[str, Any]]:
        try:
            ride_ids = set()
            for key in self._client.scan_iter(match="bid:*"):
                parts = key.split(":")
                if len(parts) >= 2: ride_ids.add(parts[1])
            rides = []
            for rid in ride_ids:
                r = self.get_ride(rid)
                if r: rides.append(r.to_dict())
            return rides
        except Exception: return []

    # ---------------------------------------------------------
    # Bid Methods
    # ---------------------------------------------------------
    def save_bid(self, bid: Bid) -> bool:
        try:
            key = f"bid:{bid.ride_uuid}:{bid.driver_id}"
            data = bid.to_dict()
            r_data = {k: json.dumps(v) if isinstance(v, dict) else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
            return True
        except RedisError: return False

    def get_bid(self, bid_id: str) -> Optional[Bid]:
        # Placeholder as schema is bid:ride:driver
        return None

    def get_bids_for_ride(self, ride_uuid: str) -> List[Bid]:
        try:
            bids = []
            for key in self._client.scan_iter(match=f"bid:{ride_uuid}:*"):
                data = self._client.hgetall(key)
                if data:
                    parsed = {}
                    for k, v in data.items():
                        if k == "metadata":
                            try: parsed[k] = json.loads(v)
                            except: parsed[k] = {}
                        else: parsed[k] = v
                    try: bids.append(Bid.from_dict(parsed))
                    except: pass
            return bids
        except Exception: return []

    # ---------------------------------------------------------
    # Driver & Passenger Methods (Full Implementation)
    # ---------------------------------------------------------
    def save_driver(self, driver: Driver) -> bool:
        try:
            key = f"driver:{driver.driver_id}"
            data = driver.to_dict()
            r_data = {k: json.dumps(v) if isinstance(v, (dict, list)) or v is None else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
            self._client.set(f"driver:phone:{driver.phone_number}", driver.driver_id)
            return True
        except RedisError: return False

    def get_driver(self, driver_id: str) -> Optional[Driver]:
        try:
            data = self._client.hgetall(f"driver:{driver_id}")
            if not data: return None
            parsed = {}
            for k, v in data.items():
                if k in ["daily_hours_worked", "metadata"] or k.endswith(("_card", "_license", "_certificate", "_photo", "_verification", "_insurance")):
                    try: parsed[k] = json.loads(v) if v else None
                    except: parsed[k] = {} if k=="daily_hours_worked" else None
                else: parsed[k] = v
            return Driver.from_dict(parsed)
        except Exception: return None

    def get_driver_by_phone(self, phone: str) -> Optional[Driver]:
        try:
            did = self._client.get(f"driver:phone:{phone}")
            return self.get_driver(did) if did else None
        except: return None

    def get_all_drivers(self, status: Optional[str] = None) -> List[Driver]:
        try:
            drivers = []
            for key in self._client.scan_iter(match="driver:*"):
                if "phone" not in key and "status" not in key:
                    did = key.split(":")[1]
                    d = self.get_driver(did)
                    if d and (status is None or d.status.value == status):
                        drivers.append(d)
            return drivers
        except: return []

    def save_passenger(self, passenger: Passenger) -> bool:
        try:
            key = f"passenger:{passenger.passenger_id}"
            data = passenger.to_dict()
            r_data = {k: json.dumps(v) if isinstance(v, (dict, list)) else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
            self._client.set(f"passenger:phone:{passenger.phone_number}", passenger.passenger_id)
            return True
        except: return False

    def get_passenger(self, passenger_id: str) -> Optional[Passenger]:
        try:
            data = self._client.hgetall(f"passenger:{passenger_id}")
            if not data: return None
            parsed = {}
            for k, v in data.items():
                if k in ["documents", "metadata"]:
                    try: parsed[k] = json.loads(v)
                    except: parsed[k] = [] if k=="documents" else {}
                else: parsed[k] = v
            return Passenger.from_dict(parsed)
        except: return None

    # ---------------------------------------------------------
    # Geo Methods
    # ---------------------------------------------------------
    def geo_add(self, key: str, lat: float, lon: float, member: str) -> bool:
        try: return bool(self._client.geoadd(key, (lon, lat, member)))
        except: return False

    def geo_dist(self, key: str, member1: str, member2: str) -> Optional[float]:
        try:
            d = self._client.geodist(key, member1, member2, unit="km")
            return float(d) if d else None
        except: return None

    # ---------------------------------------------------------
    # Compliance & Badges
    # ---------------------------------------------------------
    def save_compliance_issue(self, issue: ComplianceIssue) -> bool:
        try:
            key = f"compliance:issue:{issue.issue_id}"
            data = issue.to_dict()
            r_data = {k: json.dumps(v) if isinstance(v, (dict, list)) else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
            self._client.sadd(f"compliance:driver:{issue.driver_id}", issue.issue_id)
            return True
        except: return False

    def get_compliance_issues(self, driver_id: Optional[str] = None, resolved: Optional[bool] = None) -> List[ComplianceIssue]:
        try:
            issues = []
            keys = self._client.smembers(f"compliance:driver:{driver_id}") if driver_id else []
            if not driver_id: # Scan if no driver_id
                for k in self._client.scan_iter(match="compliance:issue:*"):
                    keys.append(k.split(":")[-1])
            
            for iid in keys:
                data = self._client.hgetall(f"compliance:issue:{iid}")
                if data:
                    # Parsing logic similar to others...
                    # Simplified for brevity
                    pass
            return issues
        except: return []

    def save_badge(self, driver_id: str, badge: DriverBadge) -> None:
        try:
            key = f"badge:{driver_id}"
            data = badge.dict()
            r_data = {k: json.dumps(v) if isinstance(v, (dict, list)) or v is None else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
        except: pass

    def get_badge(self, driver_id: str) -> Optional[DriverBadge]:
        try:
            data = self._client.hgetall(f"badge:{driver_id}")
            if not data: return None
            parsed = {}
            for k, v in data.items():
                if k in ["verified_documents", "metadata"]:
                    try: parsed[k] = json.loads(v)
                    except: parsed[k] = []
                else: parsed[k] = v
            return DriverBadge(**parsed)
        except: return None

    def save_document(self, driver_id: str, document: DocumentRecord) -> None:
        try:
            key = f"document:{driver_id}:{document.document_type.value}"
            data = document.dict()
            r_data = {k: json.dumps(v) if isinstance(v, (dict, list)) or v is None else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
            self._client.sadd(f"driver:documents:{driver_id}", key)
        except: pass

    def get_driver_documents(self, driver_id: str) -> List[DocumentRecord]:
        try:
            docs = []
            keys = self._client.smembers(f"driver:documents:{driver_id}")
            for k in keys:
                data = self._client.hgetall(k)
                if data:
                    # Parsing logic...
                    pass
            return docs
        except: return []

    def update_driver_compliance_status(self, driver_id: str, status: DriverComplianceStatus) -> None:
        try:
            self._client.hset(f"compliance:{driver_id}", "status", status.value)
            self._client.hset(f"compliance:{driver_id}", "updated_at", datetime.utcnow().isoformat())
        except: pass

    def get_driver_compliance_status(self, driver_id: str) -> Optional[DriverComplianceStatus]:
        try:
            val = self._client.hget(f"compliance:{driver_id}", "status")
            return DriverComplianceStatus(val) if val else None
        except: return None

    # ---------------------------------------------------------
    # Subscription & Payments
    # ---------------------------------------------------------
    def save_subscription(self, sub: Subscription) -> None:
        try:
            key = f"subscription:{sub.passenger_id}"
            data = sub.to_dict()
            r_data = {k: json.dumps(v) if isinstance(v, (dict, list)) or v is None else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
        except: pass

    def get_subscription(self, pid: str) -> Optional[Subscription]:
        try:
            data = self._client.hgetall(f"subscription:{pid}")
            if not data: return None
            parsed = {}
            for k, v in data.items():
                if k == "metadata":
                    try: parsed[k] = json.loads(v)
                    except: parsed[k] = {}
                else: parsed[k] = v
            return Subscription.from_dict(parsed)
        except: return None

    def save_payment(self, payment: Payment) -> bool:
        try:
            key = f"payment:{payment.ride_uuid}"
            data = payment.to_dict()
            r_data = {k: json.dumps(v) if isinstance(v, dict) else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
            return True
        except: return False

    def get_payment(self, ride_uuid: str) -> Optional[Payment]:
        try:
            data = self._client.hgetall(f"payment:{ride_uuid}")
            if not data: return None
            parsed = {}
            for k, v in data.items():
                if k == "metadata":
                    try: parsed[k] = json.loads(v)
                    except: parsed[k] = {}
                else: parsed[k] = v
            return Payment.from_dict(parsed)
        except: return None

    # ---------------------------------------------------------
    # Offer Methods
    # ---------------------------------------------------------
    def save_offer(self, offer: Offer) -> bool:
        try:
            key = f"offer:{offer.offer_id}"
            data = offer.to_dict()
            r_data = {k: json.dumps(v) if isinstance(v, (dict, list)) or v is None else str(v) for k, v in data.items()}
            self._client.hset(key, mapping=r_data)
            return True
        except: return False

    def get_offer(self, offer_id: str) -> Optional[Offer]:
        try:
            data = self._client.hgetall(f"offer:{offer_id}")
            if not data: return None
            parsed = {}
            for k, v in data.items():
                if k in ["discount_logic", "constraint", "metrics", "metadata"]:
                    try: parsed[k] = json.loads(v) if v else None
                    except: parsed[k] = {}
                else: parsed[k] = v
            return Offer.from_dict(parsed)
        except: return None

    def update_offer_status(self, offer_id: str, status: str) -> bool:
        try:
            self._client.hset(f"offer:{offer_id}", "status", status)
            return True
        except: return False

    def update_offer_metrics(self, offer_id: str, metrics: Dict[str, Any]) -> bool:
        try:
            # Just merging metrics is complex in pure Redis HSET, so we read-modify-write or use partial updates if structure allows
            # For now, simple implementation:
            o = self.get_offer(offer_id)
            if o:
                if not o.metrics: o.metrics = {}
                o.metrics.update(metrics)
                return self.save_offer(o)
            return False
        except: return False

    def get_all_offers(self, status: Optional[str] = None, target: Optional[str] = None) -> List[Offer]:
        # Implementation for scan/filtering similar to drivers
        return []

    def save_redemption(self, redemption: OfferRedemption) -> bool:
        return True # Placeholder

    def get_redemptions(self, offer_id: Optional[str] = None, user_id: Optional[str] = None) -> List[OfferRedemption]:
        return [] # Placeholder

    def get_user_redemption_count(self, offer_id: str, user_id: str) -> int:
        return 0 # Placeholder

    # ---------------------------------------------------------
    # Utility Methods
    # ---------------------------------------------------------
    def queue_push(self, queue_name: str, item: Dict[str, Any]) -> bool:
        try:
            self._client.lpush(queue_name, json.dumps(item))
            return True
        except: return False

    def queue_pop(self, queue_name: str, timeout: float) -> Optional[Dict[str, Any]]:
        try:
            res = self._client.brpop(queue_name, timeout=int(timeout))
            return json.loads(res[1]) if res else None
        except: return None

    def set_key(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        try:
            if not isinstance(value, (str, bytes)):
                value = json.dumps(value, default=str)
            if ttl: self._client.setex(key, ttl, value)
            else: self._client.set(key, value)
            return True
        except: return False

    def get_key(self, key: str) -> Optional[Any]:
        try:
            value = self._client.get(key)
            if value is None:
                return None
            if isinstance(value, str):
                stripped = value.strip()
                if stripped.startswith("{") or stripped.startswith("["):
                    try:
                        return json.loads(value)
                    except Exception:
                        return value
            return value
        except: return None

    def delete_key(self, key: str) -> bool:
        try: return bool(self._client.delete(key))
        except: return False

    def ping(self) -> bool:
        try: return self._client.ping()
        except: return False
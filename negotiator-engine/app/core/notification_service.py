"""
Navigate Notification Service - Level 2100
Unified notification system for Customer, Driver, and Admin apps.

NO SMS - All notifications via Navigate app (FCM/APNs).
Color-coded priority system for visual distinction.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4
import json


class NotificationPriority(str, Enum):
    """Priority levels with associated colors"""
    CRITICAL = "critical"  # Red #FF0000 - Immediate action required
    HIGH = "high"          # Orange #FF6600 - Important, time-sensitive
    MEDIUM = "medium"      # Yellow #FFCC00 - Normal priority
    LOW = "low"            # Green #00CC00 - Informational
    INFO = "info"          # Blue #0066FF - General updates


class NotificationChannel(str, Enum):
    """Notification delivery channels"""
    PUSH = "push"          # FCM/APNs push notification
    IN_APP = "in_app"      # In-app notification center
    BOTH = "both"          # Both push and in-app


class NotificationType(str, Enum):
    """Types of notifications"""
    # Booking related
    BOOKING_CREATED = "booking_created"
    BOOKING_CONFIRMED = "booking_confirmed"
    BOOKING_CANCELLED = "booking_cancelled"
    DRIVER_ASSIGNED = "driver_assigned"
    DRIVER_ARRIVED = "driver_arrived"
    RIDE_STARTED = "ride_started"
    RIDE_COMPLETED = "ride_completed"
    
    # Auction related
    AUCTION_STARTED = "auction_started"
    AUCTION_BID_PLACED = "auction_bid_placed"
    AUCTION_WON = "auction_won"
    AUCTION_LOST = "auction_lost"
    AUCTION_EXPIRED = "auction_expired"
    
    # Payment related
    PAYMENT_RECEIVED = "payment_received"
    PAYMENT_FAILED = "payment_failed"
    REFUND_PROCESSED = "refund_processed"
    PAYOUT_CREDITED = "payout_credited"
    
    # Verification related
    KYC_PENDING = "kyc_pending"
    KYC_APPROVED = "kyc_approved"
    KYC_REJECTED = "kyc_rejected"
    DOCUMENT_REQUIRED = "document_required"
    
    # Driver specific
    NEW_BOOKING_REQUEST = "new_booking_request"
    BOOKING_TIMEOUT = "booking_timeout"
    EARNINGS_UPDATE = "earnings_update"
    INCENTIVE_EARNED = "incentive_earned"
    
    # Safety/Emergency
    SOS_ALERT = "sos_alert"
    SAFETY_CHECK = "safety_check"
    EMERGENCY_CONTACT = "emergency_contact"
    
    # System
    APP_UPDATE = "app_update"
    MAINTENANCE = "maintenance"
    PROMO_OFFER = "promo_offer"
    GENERAL = "general"


# Priority colors for UI
PRIORITY_COLORS = {
    NotificationPriority.CRITICAL: {
        "hex": "#FF0000",
        "rgb": (255, 0, 0),
        "name": "Red",
        "icon": "🔴",
        "sound": "critical_alert",
        "vibration_pattern": [0, 500, 200, 500, 200, 500],
    },
    NotificationPriority.HIGH: {
        "hex": "#FF6600",
        "rgb": (255, 102, 0),
        "name": "Orange",
        "icon": "🟠",
        "sound": "high_alert",
        "vibration_pattern": [0, 400, 200, 400],
    },
    NotificationPriority.MEDIUM: {
        "hex": "#FFCC00",
        "rgb": (255, 204, 0),
        "name": "Yellow",
        "icon": "🟡",
        "sound": "default",
        "vibration_pattern": [0, 300, 100, 300],
    },
    NotificationPriority.LOW: {
        "hex": "#00CC00",
        "rgb": (0, 204, 0),
        "name": "Green",
        "icon": "🟢",
        "sound": "soft",
        "vibration_pattern": [0, 200],
    },
    NotificationPriority.INFO: {
        "hex": "#0066FF",
        "rgb": (0, 102, 255),
        "name": "Blue",
        "icon": "🔵",
        "sound": "info",
        "vibration_pattern": [0, 100],
    },
}


# Default priority by notification type
DEFAULT_PRIORITIES = {
    # Critical - Immediate action required
    NotificationType.SOS_ALERT: NotificationPriority.CRITICAL,
    NotificationType.EMERGENCY_CONTACT: NotificationPriority.CRITICAL,
    NotificationType.PAYMENT_FAILED: NotificationPriority.CRITICAL,
    
    # High - Time sensitive
    NotificationType.NEW_BOOKING_REQUEST: NotificationPriority.HIGH,
    NotificationType.DRIVER_ASSIGNED: NotificationPriority.HIGH,
    NotificationType.DRIVER_ARRIVED: NotificationPriority.HIGH,
    NotificationType.AUCTION_WON: NotificationPriority.HIGH,
    NotificationType.KYC_REJECTED: NotificationPriority.HIGH,
    NotificationType.DOCUMENT_REQUIRED: NotificationPriority.HIGH,
    
    # Medium - Normal
    NotificationType.BOOKING_CREATED: NotificationPriority.MEDIUM,
    NotificationType.BOOKING_CONFIRMED: NotificationPriority.MEDIUM,
    NotificationType.RIDE_STARTED: NotificationPriority.MEDIUM,
    NotificationType.RIDE_COMPLETED: NotificationPriority.MEDIUM,
    NotificationType.AUCTION_STARTED: NotificationPriority.MEDIUM,
    NotificationType.AUCTION_BID_PLACED: NotificationPriority.MEDIUM,
    NotificationType.PAYMENT_RECEIVED: NotificationPriority.MEDIUM,
    NotificationType.PAYOUT_CREDITED: NotificationPriority.MEDIUM,
    
    # Low - Informational
    NotificationType.BOOKING_CANCELLED: NotificationPriority.LOW,
    NotificationType.AUCTION_LOST: NotificationPriority.LOW,
    NotificationType.AUCTION_EXPIRED: NotificationPriority.LOW,
    NotificationType.REFUND_PROCESSED: NotificationPriority.LOW,
    NotificationType.KYC_APPROVED: NotificationPriority.LOW,
    NotificationType.EARNINGS_UPDATE: NotificationPriority.LOW,
    NotificationType.INCENTIVE_EARNED: NotificationPriority.LOW,
    
    # Info - General
    NotificationType.APP_UPDATE: NotificationPriority.INFO,
    NotificationType.MAINTENANCE: NotificationPriority.INFO,
    NotificationType.PROMO_OFFER: NotificationPriority.INFO,
    NotificationType.GENERAL: NotificationPriority.INFO,
    NotificationType.SAFETY_CHECK: NotificationPriority.INFO,
    NotificationType.KYC_PENDING: NotificationPriority.INFO,
    NotificationType.BOOKING_TIMEOUT: NotificationPriority.INFO,
}


@dataclass
class Notification:
    """Notification data structure"""
    notification_id: str
    user_id: str
    user_type: str  # customer, driver, admin
    
    notification_type: NotificationType
    priority: NotificationPriority
    channel: NotificationChannel
    
    title: str
    body: str
    
    # Visual
    color: str
    icon: str
    image_url: Optional[str] = None
    
    # Action
    action_url: Optional[str] = None
    action_data: Dict[str, Any] = field(default_factory=dict)
    
    # Sound/Vibration
    sound: str = "default"
    vibration_pattern: List[int] = field(default_factory=list)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    
    # Status
    delivered: bool = False
    delivered_at: Optional[datetime] = None
    read: bool = False
    read_at: Optional[datetime] = None
    clicked: bool = False
    clicked_at: Optional[datetime] = None
    
    def to_fcm_payload(self) -> Dict[str, Any]:
        """Convert to FCM payload format"""
        return {
            "message": {
                "token": "",  # Set by caller
                "notification": {
                    "title": self.title,
                    "body": self.body,
                    "image": self.image_url,
                },
                "android": {
                    "priority": "high" if self.priority in [NotificationPriority.CRITICAL, NotificationPriority.HIGH] else "normal",
                    "notification": {
                        "color": self.color,
                        "sound": self.sound,
                        "channel_id": f"navigate_{self.priority.value}",
                        "click_action": "FLUTTER_NOTIFICATION_CLICK",
                    },
                },
                "apns": {
                    "payload": {
                        "aps": {
                            "alert": {
                                "title": self.title,
                                "body": self.body,
                            },
                            "sound": f"{self.sound}.wav",
                            "badge": 1,
                            "mutable-content": 1,
                        },
                    },
                },
                "data": {
                    "notification_id": self.notification_id,
                    "type": self.notification_type.value,
                    "priority": self.priority.value,
                    "color": self.color,
                    "action_url": self.action_url or "",
                    "action_data": json.dumps(self.action_data),
                    "created_at": self.created_at.isoformat(),
                },
            },
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage/API response"""
        return {
            "notification_id": self.notification_id,
            "user_id": self.user_id,
            "user_type": self.user_type,
            "notification_type": self.notification_type.value,
            "priority": self.priority.value,
            "channel": self.channel.value,
            "title": self.title,
            "body": self.body,
            "color": self.color,
            "icon": self.icon,
            "image_url": self.image_url,
            "action_url": self.action_url,
            "action_data": self.action_data,
            "sound": self.sound,
            "vibration_pattern": self.vibration_pattern,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "delivered": self.delivered,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
            "read": self.read,
            "read_at": self.read_at.isoformat() if self.read_at else None,
            "clicked": self.clicked,
            "clicked_at": self.clicked_at.isoformat() if self.clicked_at else None,
        }


class NavigateNotificationService:
    """
    Unified notification service for Navigate platform.
    
    Features:
    - Color-coded priority (Critical=Red, High=Orange, Medium=Yellow, Low=Green, Info=Blue)
    - FCM/APNs push notifications
    - In-app notification center
    - No SMS (cost saving)
    - Delivery tracking
    - Read receipts
    """
    
    def __init__(self, fcm_client=None, apns_client=None, redis_client=None, db_client=None):
        self.fcm = fcm_client
        self.apns = apns_client
        self.redis = redis_client
        self.db = db_client
        
        # In-memory queue for testing
        self._queue: List[Notification] = []
        self._user_tokens: Dict[str, Dict[str, str]] = {}  # user_id -> {fcm_token, apns_token}
    
    # =========================================================================
    # NOTIFICATION CREATION
    # =========================================================================
    
    def create_notification(
        self,
        user_id: str,
        user_type: str,
        notification_type: NotificationType,
        title: str,
        body: str,
        priority: Optional[NotificationPriority] = None,
        channel: NotificationChannel = NotificationChannel.BOTH,
        action_url: Optional[str] = None,
        action_data: Optional[Dict] = None,
        image_url: Optional[str] = None,
    ) -> Notification:
        """Create a new notification"""
        
        # Use default priority if not specified
        if priority is None:
            priority = DEFAULT_PRIORITIES.get(notification_type, NotificationPriority.MEDIUM)
        
        # Get priority styling
        style = PRIORITY_COLORS[priority]
        
        notification = Notification(
            notification_id=f"NTF{uuid4().hex[:12].upper()}",
            user_id=user_id,
            user_type=user_type,
            notification_type=notification_type,
            priority=priority,
            channel=channel,
            title=title,
            body=body,
            color=style["hex"],
            icon=style["icon"],
            image_url=image_url,
            action_url=action_url,
            action_data=action_data or {},
            sound=style["sound"],
            vibration_pattern=style["vibration_pattern"],
        )
        
        return notification
    
    # =========================================================================
    # SENDING NOTIFICATIONS
    # =========================================================================
    
    async def send(self, notification: Notification) -> bool:
        """Send notification via appropriate channel"""
        success = False
        
        if notification.channel in [NotificationChannel.PUSH, NotificationChannel.BOTH]:
            success = await self._send_push(notification)
        
        if notification.channel in [NotificationChannel.IN_APP, NotificationChannel.BOTH]:
            await self._store_in_app(notification)
            success = True
        
        return success
    
    async def _send_push(self, notification: Notification) -> bool:
        """Send push notification via FCM/APNs"""
        user_tokens = self._user_tokens.get(notification.user_id, {})
        
        fcm_token = user_tokens.get("fcm_token")
        apns_token = user_tokens.get("apns_token")
        
        success = False
        
        # Send via FCM (Android)
        if fcm_token and self.fcm:
            try:
                payload = notification.to_fcm_payload()
                payload["message"]["token"] = fcm_token
                await self.fcm.send(payload)
                success = True
            except Exception as e:
                print(f"FCM send failed: {e}")
        
        # Send via APNs (iOS)
        if apns_token and self.apns:
            try:
                # TODO: Implement APNs sending
                success = True
            except Exception as e:
                print(f"APNs send failed: {e}")
        
        if success:
            notification.delivered = True
            notification.delivered_at = datetime.utcnow()
        
        return success
    
    async def _store_in_app(self, notification: Notification):
        """Store notification in database for in-app display"""
        self._queue.append(notification)
        
        if self.db:
            await self.db.notifications.insert_one(notification.to_dict())
        
        if self.redis:
            # Store in Redis for quick access
            key = f"notifications:{notification.user_id}"
            await self.redis.lpush(key, json.dumps(notification.to_dict()))
            await self.redis.ltrim(key, 0, 99)  # Keep last 100
    
    # =========================================================================
    # BATCH SENDING
    # =========================================================================
    
    async def send_batch(self, notifications: List[Notification]) -> Dict[str, int]:
        """Send multiple notifications"""
        results = {"success": 0, "failed": 0}
        
        tasks = [self.send(n) for n in notifications]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)
        
        for outcome in outcomes:
            if outcome is True:
                results["success"] += 1
            else:
                results["failed"] += 1
        
        return results
    
    async def broadcast(
        self,
        user_ids: List[str],
        user_type: str,
        notification_type: NotificationType,
        title: str,
        body: str,
        **kwargs,
    ) -> Dict[str, int]:
        """Broadcast notification to multiple users"""
        notifications = [
            self.create_notification(
                user_id=uid,
                user_type=user_type,
                notification_type=notification_type,
                title=title,
                body=body,
                **kwargs,
            )
            for uid in user_ids
        ]
        
        return await self.send_batch(notifications)
    
    # =========================================================================
    # NOTIFICATION RETRIEVAL
    # =========================================================================
    
    async def get_user_notifications(
        self,
        user_id: str,
        page: int = 1,
        page_size: int = 20,
        priority: Optional[NotificationPriority] = None,
        unread_only: bool = False,
    ) -> Dict[str, Any]:
        """Get notifications for a user"""
        
        # Filter from in-memory queue (replace with DB query in production)
        notifications = [
            n for n in self._queue
            if n.user_id == user_id
            and (priority is None or n.priority == priority)
            and (not unread_only or not n.read)
        ]
        
        # Sort by created_at desc
        notifications.sort(key=lambda n: n.created_at, reverse=True)
        
        # Paginate
        total = len(notifications)
        start = (page - 1) * page_size
        end = start + page_size
        
        return {
            "notifications": [n.to_dict() for n in notifications[start:end]],
            "total": total,
            "page": page,
            "page_size": page_size,
            "unread_count": len([n for n in notifications if not n.read]),
            "priority_colors": {p.value: PRIORITY_COLORS[p] for p in NotificationPriority},
        }
    
    async def mark_read(self, notification_id: str, user_id: str) -> bool:
        """Mark notification as read"""
        for n in self._queue:
            if n.notification_id == notification_id and n.user_id == user_id:
                n.read = True
                n.read_at = datetime.utcnow()
                
                if self.db:
                    await self.db.notifications.update_one(
                        {"notification_id": notification_id},
                        {"$set": {"read": True, "read_at": n.read_at.isoformat()}},
                    )
                
                return True
        
        return False
    
    async def mark_all_read(self, user_id: str) -> int:
        """Mark all notifications as read for a user"""
        count = 0
        now = datetime.utcnow()
        
        for n in self._queue:
            if n.user_id == user_id and not n.read:
                n.read = True
                n.read_at = now
                count += 1
        
        if self.db:
            result = await self.db.notifications.update_many(
                {"user_id": user_id, "read": False},
                {"$set": {"read": True, "read_at": now.isoformat()}},
            )
            count = result.modified_count
        
        return count
    
    # =========================================================================
    # TOKEN MANAGEMENT
    # =========================================================================
    
    async def register_token(
        self,
        user_id: str,
        fcm_token: Optional[str] = None,
        apns_token: Optional[str] = None,
    ):
        """Register push notification tokens for a user"""
        if user_id not in self._user_tokens:
            self._user_tokens[user_id] = {}
        
        if fcm_token:
            self._user_tokens[user_id]["fcm_token"] = fcm_token
        
        if apns_token:
            self._user_tokens[user_id]["apns_token"] = apns_token
        
        if self.redis:
            await self.redis.hset(f"user_tokens:{user_id}", mapping=self._user_tokens[user_id])
    
    async def unregister_token(self, user_id: str):
        """Remove push notification tokens for a user"""
        self._user_tokens.pop(user_id, None)
        
        if self.redis:
            await self.redis.delete(f"user_tokens:{user_id}")
    
    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================
    
    async def notify_booking_created(self, user_id: str, booking_id: str, vehicle_name: str):
        """Notify customer about booking creation"""
        notification = self.create_notification(
            user_id=user_id,
            user_type="customer",
            notification_type=NotificationType.BOOKING_CREATED,
            title="Booking Created",
            body=f"Your {vehicle_name} booking is confirmed. Finding driver...",
            action_url=f"/booking/{booking_id}",
            action_data={"booking_id": booking_id},
        )
        await self.send(notification)
    
    async def notify_driver_assigned(
        self,
        user_id: str,
        booking_id: str,
        driver_name: str,
        eta_minutes: int,
    ):
        """Notify customer about driver assignment"""
        notification = self.create_notification(
            user_id=user_id,
            user_type="customer",
            notification_type=NotificationType.DRIVER_ASSIGNED,
            title="Driver Assigned",
            body=f"{driver_name} is on the way. ETA: {eta_minutes} mins",
            action_url=f"/booking/{booking_id}/track",
            action_data={"booking_id": booking_id, "eta_minutes": eta_minutes},
        )
        await self.send(notification)
    
    async def notify_new_booking_request(
        self,
        driver_id: str,
        booking_id: str,
        pickup_address: str,
        fare: float,
    ):
        """Notify driver about new booking request"""
        notification = self.create_notification(
            user_id=driver_id,
            user_type="driver",
            notification_type=NotificationType.NEW_BOOKING_REQUEST,
            title="New Booking Request",
            body=f"₹{fare:.0f} - {pickup_address}",
            priority=NotificationPriority.CRITICAL,  # Critical for drivers
            action_url=f"/driver/booking/{booking_id}",
            action_data={"booking_id": booking_id, "fare": fare},
        )
        await self.send(notification)
    
    async def notify_auction_won(
        self,
        driver_id: str,
        booking_id: str,
        winning_bid: float,
    ):
        """Notify driver about winning auction"""
        notification = self.create_notification(
            user_id=driver_id,
            user_type="driver",
            notification_type=NotificationType.AUCTION_WON,
            title="You Won the Bid!",
            body=f"Your bid of ₹{winning_bid:.0f} was accepted. Proceed to pickup.",
            action_url=f"/driver/booking/{booking_id}",
            action_data={"booking_id": booking_id, "winning_bid": winning_bid},
        )
        await self.send(notification)
    
    async def notify_cancellation(
        self,
        user_id: str,
        user_type: str,
        booking_id: str,
        refund_amount: float,
        compensation: float = 0,
    ):
        """Notify about booking cancellation"""
        if user_type == "customer":
            body = f"Booking cancelled. Refund of ₹{refund_amount:.0f} will be processed."
        else:
            body = f"Booking cancelled by customer. Compensation of ₹{compensation:.0f} credited."
        
        notification = self.create_notification(
            user_id=user_id,
            user_type=user_type,
            notification_type=NotificationType.BOOKING_CANCELLED,
            title="Booking Cancelled",
            body=body,
            action_data={"booking_id": booking_id, "refund_amount": refund_amount},
        )
        await self.send(notification)
    
    async def notify_sos(self, user_id: str, user_type: str, booking_id: str, location: Dict):
        """Send SOS alert - highest priority"""
        notification = self.create_notification(
            user_id=user_id,
            user_type=user_type,
            notification_type=NotificationType.SOS_ALERT,
            title="🚨 SOS ALERT",
            body="Emergency help requested. Support team notified.",
            priority=NotificationPriority.CRITICAL,
            action_url=f"/sos/{booking_id}",
            action_data={"booking_id": booking_id, "location": location},
        )
        await self.send(notification)
        
        # Also notify admin
        admin_notification = self.create_notification(
            user_id="admin",
            user_type="admin",
            notification_type=NotificationType.SOS_ALERT,
            title="🚨 SOS ALERT - IMMEDIATE ACTION",
            body=f"User {user_id} triggered SOS for booking {booking_id}",
            priority=NotificationPriority.CRITICAL,
            action_url=f"/admin/sos/{booking_id}",
            action_data={"booking_id": booking_id, "user_id": user_id, "location": location},
        )
        await self.send(admin_notification)


# Singleton instance
_notification_service: Optional[NavigateNotificationService] = None


def get_notification_service() -> NavigateNotificationService:
    """Get singleton notification service instance"""
    global _notification_service
    if _notification_service is None:
        _notification_service = NavigateNotificationService()
    return _notification_service

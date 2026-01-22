import asyncio
import httpx
from typing import Dict, List, Optional
from datetime import datetime
import logging
import json
from dataclasses import dataclass
import os

logger = logging.getLogger(__name__)


@dataclass
class PushNotification:
    user_id: int
    title: str
    body: str
    data: Dict
    priority: str = "high"
    notification_type: str = "general"


class AutonomousPushNotifier:
    """
    2100-level autonomous push notification system using Firebase Cloud Messaging.
    Handles OTP delivery, delegation alerts, refund notifications, and Gold Premium updates.
    """
    
    def __init__(self):
        self.fcm_server_key = os.getenv("FCM_SERVER_KEY", "")
        self.firebase_project_id = os.getenv("FIREBASE_PROJECT_ID", "")
        self.fcm_endpoint = "https://fcm.googleapis.com/fcm/send"
        
        # Redis-like in-memory cache for device tokens
        self.device_tokens: Dict[int, List[str]] = {}
        
        # Queue for failed notifications (retry)
        self.retry_queue: List[PushNotification] = []
    
    async def send_otp_push(
        self,
        user_id: int,
        otp_code: str,
        expiry_minutes: int = 5
    ) -> bool:
        """
        Send OTP via push notification to Navigate app (NOT SMS).
        Critical for support portal authentication.
        """
        notification = PushNotification(
            user_id=user_id,
            title="🔐 Support Portal OTP",
            body=f"Your OTP code is: {otp_code}\nValid for {expiry_minutes} minutes",
            data={
                "type": "SUPPORT_OTP",
                "otp_code": otp_code,
                "expiry_seconds": expiry_minutes * 60,
                "timestamp": datetime.utcnow().isoformat()
            },
            priority="high",
            notification_type="otp"
        )
        
        return await self._send_push_notification(notification)
    
    async def send_delegation_acceptance_request(
        self,
        driver_id: int,
        delegation_id: int,
        owner_name: str,
        vehicle_details: Dict
    ) -> bool:
        """Push notification for POA delegation acceptance request"""
        notification = PushNotification(
            user_id=driver_id,
            title=f"🚗 Vehicle Delegation Request from {owner_name}",
            body=f"Accept delegation for {vehicle_details.get('registration_number', 'vehicle')}?",
            data={
                "type": "POA_DELEGATION_REQUEST",
                "delegation_id": delegation_id,
                "owner_name": owner_name,
                "vehicle": vehicle_details,
                "action_required": True
            },
            priority="high",
            notification_type="delegation"
        )
        
        return await self._send_push_notification(notification)
    
    async def send_refund_approved_notification(
        self,
        user_id: int,
        refund_amount: float,
        refund_id: str,
        reason: str
    ) -> bool:
        """Notification for approved refund"""
        notification = PushNotification(
            user_id=user_id,
            title="💰 Refund Approved",
            body=f"₹{refund_amount:.2f} has been credited to your wallet",
            data={
                "type": "REFUND_APPROVED",
                "refund_id": refund_id,
                "amount": refund_amount,
                "reason": reason,
                "credited_at": datetime.utcnow().isoformat()
            },
            priority="normal",
            notification_type="refund"
        )
        
        return await self._send_push_notification(notification)
    
    async def send_gold_premium_approved(
        self,
        owner_id: int,
        membership_id: int,
        vehicle_count: int
    ) -> bool:
        """Notification for Gold Premium approval"""
        notification = PushNotification(
            user_id=owner_id,
            title="🌟 Gold Premium Activated!",
            body=f"Your Gold Premium membership for {vehicle_count} vehicles is now active",
            data={
                "type": "GOLD_PREMIUM_APPROVED",
                "membership_id": membership_id,
                "vehicle_count": vehicle_count,
                "approved_at": datetime.utcnow().isoformat()
            },
            priority="normal",
            notification_type="gold_premium"
        )
        
        return await self._send_push_notification(notification)
    
    async def send_delegation_accepted(
        self,
        owner_id: int,
        driver_name: str,
        vehicle_reg: str,
        delegation_id: int
    ) -> bool:
        """Notification when driver accepts delegation"""
        notification = PushNotification(
            user_id=owner_id,
            title="✅ Delegation Accepted",
            body=f"{driver_name} accepted delegation for {vehicle_reg}",
            data={
                "type": "POA_DELEGATION_ACCEPTED",
                "delegation_id": delegation_id,
                "driver_name": driver_name,
                "vehicle_registration": vehicle_reg,
                "accepted_at": datetime.utcnow().isoformat()
            },
            priority="normal",
            notification_type="delegation"
        )
        
        return await self._send_push_notification(notification)
    
    async def _send_push_notification(self, notification: PushNotification) -> bool:
        """
        Core FCM push notification sender.
        Returns True if sent successfully.
        """
        try:
            device_tokens = self.device_tokens.get(notification.user_id, [])
            
            if not device_tokens:
                logger.warning(f"No device tokens for user {notification.user_id}")
                return False
            
            if not self.fcm_server_key:
                logger.error("FCM_SERVER_KEY not configured")
                return False
            
            # Send to all user devices
            success_count = 0
            for token in device_tokens:
                result = await self._send_to_fcm(token, notification)
                if result:
                    success_count += 1
            
            if success_count == 0:
                # Add to retry queue
                self.retry_queue.append(notification)
                return False
            
            logger.info(f"Push sent to {success_count}/{len(device_tokens)} devices for user {notification.user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Push notification error: {e}")
            self.retry_queue.append(notification)
            return False
    
    async def _send_to_fcm(self, device_token: str, notification: PushNotification) -> bool:
        """Send to Firebase Cloud Messaging"""
        try:
            headers = {
                "Authorization": f"key={self.fcm_server_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "to": device_token,
                "priority": notification.priority,
                "notification": {
                    "title": notification.title,
                    "body": notification.body,
                    "sound": "default",
                    "badge": "1"
                },
                "data": notification.data
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.fcm_endpoint,
                    headers=headers,
                    json=payload,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return True
                else:
                    logger.error(f"FCM error: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"FCM send error: {e}")
            return False
    
    async def register_device_token(self, user_id: int, device_token: str):
        """Register user's device token for push notifications"""
        if user_id not in self.device_tokens:
            self.device_tokens[user_id] = []
        
        if device_token not in self.device_tokens[user_id]:
            self.device_tokens[user_id].append(device_token)
            logger.info(f"Registered device token for user {user_id}")
    
    async def unregister_device_token(self, user_id: int, device_token: str):
        """Unregister device token (on logout)"""
        if user_id in self.device_tokens:
            if device_token in self.device_tokens[user_id]:
                self.device_tokens[user_id].remove(device_token)
                logger.info(f"Unregistered device token for user {user_id}")
    
    async def retry_failed_notifications(self):
        """Background worker to retry failed notifications"""
        while True:
            try:
                if self.retry_queue:
                    logger.info(f"Retrying {len(self.retry_queue)} failed notifications")
                    
                    # Process retry queue
                    current_queue = self.retry_queue.copy()
                    self.retry_queue.clear()
                    
                    for notification in current_queue:
                        success = await self._send_push_notification(notification)
                        if not success:
                            # Keep in queue if still failing
                            self.retry_queue.append(notification)
                
                await asyncio.sleep(60)  # Retry every minute
                
            except Exception as e:
                logger.error(f"Retry worker error: {e}")
                await asyncio.sleep(30)


# Singleton instance
push_notifier = AutonomousPushNotifier()

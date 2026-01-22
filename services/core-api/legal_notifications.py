"""
Legal Email Notification System
Monitors legal@navigate-india.com emails and notifies admin panel
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime
import redis
import json
from .email_service import send_legal_notification_email
from .config import get_config

router = APIRouter(prefix="/api/legal", tags=["Legal Notifications"])

config = get_config()
redis_client = redis.from_url(config.REDIS_URL, decode_responses=True)


# ============================================================================
# MODELS
# ============================================================================

class LegalNotification(BaseModel):
    """Legal notification model"""
    id: str
    subject: str
    sender_email: EmailStr
    sender_name: str
    message: str
    category: str  # dispute, gst, compliance, legal, audit, other
    priority: str  # low, normal, high, urgent
    status: str  # unread, read, in_progress, resolved
    created_at: str
    read_at: Optional[str] = None
    resolved_at: Optional[str] = None
    admin_notes: Optional[str] = None


class CreateLegalNotificationRequest(BaseModel):
    """Request to create legal notification"""
    subject: str
    sender_email: EmailStr
    sender_name: str
    message: str
    category: str = "other"
    priority: str = "normal"


class UpdateNotificationStatusRequest(BaseModel):
    """Update notification status"""
    status: str
    admin_notes: Optional[str] = None


# ============================================================================
# LEGAL NOTIFICATION ENDPOINTS
# ============================================================================

@router.post("/notifications/create")
async def create_legal_notification(request: CreateLegalNotificationRequest):
    """
    Create a legal notification (triggered when email sent to legal@navigate-india.com)
    This can be called by customer-ui, driver-ui, or external webhook
    """
    notification_id = f"LEG{int(datetime.utcnow().timestamp())}"
    
    notification = LegalNotification(
        id=notification_id,
        subject=request.subject,
        sender_email=request.sender_email,
        sender_name=request.sender_name,
        message=request.message,
        category=request.category,
        priority=request.priority,
        status="unread",
        created_at=datetime.utcnow().isoformat()
    )
    
    # Store in Redis
    redis_client.setex(
        f"legal_notification:{notification_id}",
        86400 * 90,  # 90 days retention
        json.dumps(notification.dict())
    )
    
    # Add to unread queue
    redis_client.lpush("legal_notifications:unread", notification_id)
    
    # Increment unread counter
    redis_client.incr("legal_notifications:unread_count")
    
    # Send email to legal team
    await send_legal_notification_email(
        subject=request.subject,
        body=request.message,
        sender_email=request.sender_email,
        sender_name=request.sender_name,
        priority=request.priority
    )
    
    # Trigger admin panel notification via Redis Pub/Sub
    redis_client.publish("admin_notifications", json.dumps({
        "type": "legal_email",
        "notification_id": notification_id,
        "subject": request.subject,
        "priority": request.priority,
        "timestamp": datetime.utcnow().isoformat()
    }))
    
    return {
        "success": True,
        "notification_id": notification_id,
        "message": "Legal team notified and admin panel updated"
    }


@router.get("/notifications/unread")
async def get_unread_legal_notifications(limit: int = 50):
    """
    Get unread legal notifications for admin panel
    """
    notification_ids = redis_client.lrange("legal_notifications:unread", 0, limit - 1)
    
    notifications = []
    for notif_id in notification_ids:
        notif_data = redis_client.get(f"legal_notification:{notif_id}")
        if notif_data:
            notifications.append(json.loads(notif_data))
    
    unread_count = redis_client.get("legal_notifications:unread_count") or "0"
    
    return {
        "notifications": notifications,
        "unread_count": int(unread_count),
        "total": len(notifications)
    }


@router.get("/notifications/all")
async def get_all_legal_notifications(
    status: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 100
):
    """
    Get all legal notifications with optional filters
    """
    if status:
        notification_ids = redis_client.lrange(f"legal_notifications:{status}", 0, limit - 1)
    else:
        # Get from multiple queues
        unread = redis_client.lrange("legal_notifications:unread", 0, limit // 3)
        in_progress = redis_client.lrange("legal_notifications:in_progress", 0, limit // 3)
        resolved = redis_client.lrange("legal_notifications:resolved", 0, limit // 3)
        notification_ids = unread + in_progress + resolved
    
    notifications = []
    for notif_id in notification_ids:
        notif_data = redis_client.get(f"legal_notification:{notif_id}")
        if notif_data:
            notif = json.loads(notif_data)
            # Filter by category if specified
            if category is None or notif.get("category") == category:
                notifications.append(notif)
    
    return {
        "notifications": notifications,
        "total": len(notifications)
    }


@router.get("/notifications/{notification_id}")
async def get_legal_notification_details(notification_id: str):
    """Get detailed legal notification"""
    notif_data = redis_client.get(f"legal_notification:{notification_id}")
    
    if not notif_data:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return json.loads(notif_data)


@router.patch("/notifications/{notification_id}/status")
async def update_notification_status(
    notification_id: str,
    request: UpdateNotificationStatusRequest
):
    """
    Update notification status (mark as read, in progress, resolved)
    """
    notif_data = redis_client.get(f"legal_notification:{notification_id}")
    
    if not notif_data:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification = json.loads(notif_data)
    old_status = notification["status"]
    new_status = request.status
    
    # Update status
    notification["status"] = new_status
    
    # Update timestamps
    if new_status == "read" and not notification.get("read_at"):
        notification["read_at"] = datetime.utcnow().isoformat()
    
    if new_status == "resolved":
        notification["resolved_at"] = datetime.utcnow().isoformat()
    
    # Update admin notes
    if request.admin_notes:
        notification["admin_notes"] = request.admin_notes
    
    # Save updated notification
    redis_client.setex(
        f"legal_notification:{notification_id}",
        86400 * 90,
        json.dumps(notification)
    )
    
    # Move between queues
    redis_client.lrem(f"legal_notifications:{old_status}", 0, notification_id)
    redis_client.lpush(f"legal_notifications:{new_status}", notification_id)
    
    # Update unread counter
    if old_status == "unread" and new_status != "unread":
        redis_client.decr("legal_notifications:unread_count")
    elif old_status != "unread" and new_status == "unread":
        redis_client.incr("legal_notifications:unread_count")
    
    return {
        "success": True,
        "notification_id": notification_id,
        "old_status": old_status,
        "new_status": new_status
    }


@router.get("/notifications/statistics")
async def get_legal_notifications_statistics():
    """Get statistics for admin dashboard"""
    unread_count = int(redis_client.get("legal_notifications:unread_count") or "0")
    in_progress_count = redis_client.llen("legal_notifications:in_progress")
    resolved_count = redis_client.llen("legal_notifications:resolved")
    
    # Get category breakdown
    categories = {}
    all_notifications = redis_client.lrange("legal_notifications:unread", 0, -1)
    all_notifications += redis_client.lrange("legal_notifications:in_progress", 0, -1)
    
    for notif_id in all_notifications:
        notif_data = redis_client.get(f"legal_notification:{notif_id}")
        if notif_data:
            notif = json.loads(notif_data)
            category = notif.get("category", "other")
            categories[category] = categories.get(category, 0) + 1
    
    return {
        "statistics": {
            "unread": unread_count,
            "in_progress": in_progress_count,
            "resolved": resolved_count,
            "total_active": unread_count + in_progress_count
        },
        "categories": categories
    }


# ============================================================================
# HELPER FUNCTION FOR INTEGRATION
# ============================================================================

async def notify_admin_legal_email(
    subject: str,
    sender_email: str,
    sender_name: str,
    message: str,
    category: str = "legal",
    priority: str = "normal"
) -> Dict[str, Any]:
    """
    Helper function to create legal notification from anywhere in the codebase
    
    Usage:
        from .legal_notifications import notify_admin_legal_email
        
        await notify_admin_legal_email(
            subject="GST Dispute - Invoice #12345",
            sender_email="customer@example.com",
            sender_name="John Doe",
            message="I have an issue with GST calculation...",
            category="gst",
            priority="high"
        )
    """
    request = CreateLegalNotificationRequest(
        subject=subject,
        sender_email=sender_email,
        sender_name=sender_name,
        message=message,
        category=category,
        priority=priority
    )
    
    return await create_legal_notification(request)

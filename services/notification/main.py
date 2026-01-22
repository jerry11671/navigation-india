"""
Navigate Notification Service
Async notifications: Push (FCM), SMS, Email
"""
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict
import httpx
import os
import redis
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

app = FastAPI(title="Navigate Notification Service", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/3")
FCM_SERVER_KEY = os.getenv("FCM_SERVER_KEY")
SMS_API_KEY = os.getenv("SMS_API_KEY")
SMS_GATEWAY_URL = os.getenv("SMS_GATEWAY_URL")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

redis_client = redis.from_url(REDIS_URL, decode_responses=True)

# ============================================================================
# MODELS
# ============================================================================

class PushNotificationRequest(BaseModel):
    user_id: str
    title: str
    message: str
    data: Optional[Dict] = None
    priority: str = "high"

class SMSRequest(BaseModel):
    mobile: str
    message: str

class EmailRequest(BaseModel):
    to_email: str
    subject: str
    body: str
    html: bool = False

# ============================================================================
# PUSH NOTIFICATIONS (Firebase FCM)
# ============================================================================

async def send_fcm_push(user_id: str, title: str, message: str, data: dict = None):
    """Send push notification via Firebase Cloud Messaging"""
    if not FCM_SERVER_KEY:
        print("FCM_SERVER_KEY not configured")
        return False
    
    # Get FCM token from Redis
    fcm_token = redis_client.get(f"fcm_token:{user_id}")
    
    if not fcm_token:
        print(f"No FCM token for user {user_id}")
        return False
    
    payload = {
        "to": fcm_token,
        "priority": "high",
        "notification": {
            "title": title,
            "body": message,
            "sound": "default"
        },
        "data": data or {}
    }
    
    headers = {
        "Authorization": f"key={FCM_SERVER_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                "https://fcm.googleapis.com/fcm/send",
                json=payload,
                headers=headers
            )
            
            if response.status_code == 200:
                print(f"Push sent to {user_id}")
                return True
            else:
                print(f"FCM error: {response.status_code} - {response.text}")
                return False
    except Exception as e:
        print(f"Error sending push: {e}")
        return False

@app.post("/notification/send-push")
async def send_push_notification(
    request: PushNotificationRequest,
    background_tasks: BackgroundTasks
):
    """Send push notification"""
    # Add to background queue
    background_tasks.add_task(
        send_fcm_push,
        request.user_id,
        request.title,
        request.message,
        request.data
    )
    
    # Store notification history
    notif_id = f"{request.user_id}:{int(datetime.utcnow().timestamp())}"
    redis_client.setex(
        f"notification:{notif_id}",
        86400 * 7,  # 7 days
        str({
            "user_id": request.user_id,
            "title": request.title,
            "message": request.message,
            "type": "push",
            "sent_at": datetime.utcnow().isoformat()
        })
    )
    
    return {
        "success": True,
        "notification_id": notif_id,
        "message": "Push notification queued"
    }

# ============================================================================
# SMS NOTIFICATIONS
# ============================================================================

async def send_sms_message(mobile: str, message: str):
    """Send SMS via gateway"""
    if not SMS_API_KEY or not SMS_GATEWAY_URL:
        print("SMS gateway not configured")
        return False
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                SMS_GATEWAY_URL,
                json={
                    "api_key": SMS_API_KEY,
                    "mobile": mobile,
                    "message": message
                }
            )
            
            if response.status_code == 200:
                print(f"SMS sent to {mobile}")
                return True
            else:
                print(f"SMS gateway error: {response.status_code}")
                return False
    except Exception as e:
        print(f"Error sending SMS: {e}")
        return False

@app.post("/notification/send-sms")
async def send_sms(request: SMSRequest, background_tasks: BackgroundTasks):
    """Send SMS notification"""
    background_tasks.add_task(send_sms_message, request.mobile, request.message)
    
    return {
        "success": True,
        "message": "SMS queued"
    }

# ============================================================================
# EMAIL NOTIFICATIONS
# ============================================================================

async def send_email_message(to_email: str, subject: str, body: str, html: bool = False):
    """Send email via SMTP"""
    if not SMTP_USER or not SMTP_PASSWORD:
        print("SMTP not configured")
        return False
    
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = SMTP_USER
        msg['To'] = to_email
        msg['Subject'] = subject
        
        if html:
            msg.attach(MIMEText(body, 'html'))
        else:
            msg.attach(MIMEText(body, 'plain'))
        
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        
        print(f"Email sent to {to_email}")
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

@app.post("/notification/send-email")
async def send_email(request: EmailRequest, background_tasks: BackgroundTasks):
    """Send email notification"""
    background_tasks.add_task(
        send_email_message,
        request.to_email,
        request.subject,
        request.body,
        request.html
    )
    
    return {
        "success": True,
        "message": "Email queued"
    }

# ============================================================================
# FCM TOKEN MANAGEMENT
# ============================================================================

@app.post("/notification/register-fcm-token")
async def register_fcm_token(user_id: str, fcm_token: str):
    """Register FCM token for user"""
    redis_client.set(f"fcm_token:{user_id}", fcm_token)
    return {"success": True, "message": "FCM token registered"}

@app.delete("/notification/unregister-fcm-token/{user_id}")
async def unregister_fcm_token(user_id: str):
    """Unregister FCM token"""
    redis_client.delete(f"fcm_token:{user_id}")
    return {"success": True, "message": "FCM token removed"}

# ============================================================================
# NOTIFICATION HISTORY
# ============================================================================

@app.get("/notification/history/{user_id}")
async def get_notification_history(user_id: str, limit: int = 20):
    """Get notification history for user"""
    # Scan for notifications
    notifications = []
    cursor = 0
    
    while len(notifications) < limit:
        cursor, keys = redis_client.scan(
            cursor,
            match=f"notification:{user_id}:*",
            count=100
        )
        
        for key in keys:
            notif_data = redis_client.get(key)
            if notif_data:
                notifications.append(eval(notif_data))
        
        if cursor == 0:
            break
    
    # Sort by timestamp
    notifications.sort(key=lambda x: x.get("sent_at", ""), reverse=True)
    
    return {
        "user_id": user_id,
        "notifications": notifications[:limit]
    }

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check"""
    health = {
        "status": "healthy",
        "service": "notification",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "dependencies": {}
    }
    
    # Check Redis
    try:
        redis_client.ping()
        health["dependencies"]["redis"] = "healthy"
    except:
        health["dependencies"]["redis"] = "unhealthy"
        health["status"] = "degraded"
    
    # Check FCM config
    health["dependencies"]["fcm"] = "configured" if FCM_SERVER_KEY else "not_configured"
    health["dependencies"]["sms"] = "configured" if SMS_API_KEY else "not_configured"
    health["dependencies"]["smtp"] = "configured" if SMTP_USER else "not_configured"
    
    return health

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8004))
    uvicorn.run(app, host="0.0.0.0", port=port)

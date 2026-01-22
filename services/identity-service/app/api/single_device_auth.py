"""
Single-device authentication API endpoints
Enforces only one active session per user at a time
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
import secrets
import hashlib

from app.core.database import get_db
from app.models.user_session import UserSession
from app.models.device import Device
from app.core.fcm_notifier import send_push_notification
from app.core.redis_client import redis_client

router = APIRouter(prefix="/auth", tags=["single-device-auth"])


@router.get("/check-device")
async def check_existing_device_login(user_id: int, db: Session = Depends(get_db)):
    """
    Check if user has an active session on another device
    Returns device info if logged in elsewhere
    """
    try:
        # Get active session for user
        active_session = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow()
        ).first()

        if not active_session:
            return {
                "has_active_session": False,
                "device_info": None
            }

        # Get device information
        device = db.query(Device).filter(Device.id == active_session.device_id).first()

        return {
            "has_active_session": True,
            "device_info": {
                "device_id": device.device_id,
                "device_model": device.device_model,
                "platform": device.platform,
                "last_active_at": active_session.last_activity_at.isoformat()
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking device: {str(e)}")


@router.post("/generate-device-switch-otp")
async def generate_device_switch_otp(
    user_id: int,
    new_device_id: str,
    timestamp: str,
    db: Session = Depends(get_db)
):
    """
    Generate OTP for device switch confirmation
    Sends push notification to old device with OTP
    """
    try:
        # Get active session
        active_session = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).first()

        if not active_session:
            raise HTTPException(status_code=404, detail="No active session found")

        # Generate 6-digit OTP
        otp_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        # Create OTP ID
        otp_id = hashlib.sha256(f"{user_id}_{new_device_id}_{timestamp}".encode()).hexdigest()[:16]

        # Store OTP in Redis with 10-minute expiry
        redis_key = f"device_switch_otp:{otp_id}"
        redis_client.setex(
            redis_key,
            600,  # 10 minutes
            f"{user_id}:{otp_code}:{new_device_id}"
        )

        # Get old device for push notification
        old_device = db.query(Device).filter(Device.id == active_session.device_id).first()

        # Send push notification to old device
        await send_push_notification(
            device_token=old_device.fcm_token,
            title="🔐 Device Login Request",
            body=f"Someone is trying to login from a new device. Your OTP: {otp_code}",
            data={
                "type": "device_switch_otp",
                "otp_id": otp_id,
                "otp_code": otp_code,
                "new_device_id": new_device_id,
                "timestamp": timestamp
            }
        )

        return {
            "success": True,
            "otp_id": otp_id,
            "message": "OTP sent to your registered device",
            "expires_in_seconds": 600
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating OTP: {str(e)}")


@router.post("/verify-device-switch")
async def verify_device_switch(
    user_id: int,
    new_device_id: str,
    otp_id: str,
    otp_code: str,
    db: Session = Depends(get_db)
):
    """
    Verify OTP and complete device switch
    Logs out old device and creates new session
    """
    try:
        # Retrieve OTP from Redis
        redis_key = f"device_switch_otp:{otp_id}"
        stored_data = redis_client.get(redis_key)

        if not stored_data:
            raise HTTPException(status_code=400, detail="OTP expired or invalid")

        # Parse stored data
        stored_user_id, stored_otp, stored_device_id = stored_data.decode().split(':')

        # Verify OTP
        if str(user_id) != stored_user_id or otp_code != stored_otp or new_device_id != stored_device_id:
            raise HTTPException(status_code=400, detail="Invalid OTP or device mismatch")

        # Delete OTP from Redis
        redis_client.delete(redis_key)

        # Deactivate old session
        old_session = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).first()

        if old_session:
            old_session.is_active = False
            old_session.logged_out_at = datetime.utcnow()
            old_session.logout_reason = "device_switch"

        # Create or get new device
        new_device = db.query(Device).filter(Device.device_id == new_device_id).first()
        
        if not new_device:
            new_device = Device(
                device_id=new_device_id,
                user_id=user_id,
                device_model="Unknown",
                platform="Unknown",
                created_at=datetime.utcnow()
            )
            db.add(new_device)
            db.flush()

        # Create new session
        access_token = secrets.token_urlsafe(32)
        refresh_token = secrets.token_urlsafe(32)

        new_session = UserSession(
            user_id=user_id,
            device_id=new_device.id,
            access_token=hashlib.sha256(access_token.encode()).hexdigest(),
            refresh_token=hashlib.sha256(refresh_token.encode()).hexdigest(),
            is_active=True,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(days=30),
            last_activity_at=datetime.utcnow()
        )

        db.add(new_session)
        db.commit()

        # Send notification to old device
        if old_session:
            old_device = db.query(Device).filter(Device.id == old_session.device_id).first()
            if old_device and old_device.fcm_token:
                await send_push_notification(
                    device_token=old_device.fcm_token,
                    title="✅ Device Switch Completed",
                    body="You have been logged out. New device is now active.",
                    data={
                        "type": "device_logout",
                        "reason": "device_switch"
                    }
                )

        return {
            "success": True,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "message": "Device switch successful",
            "expires_at": new_session.expires_at.isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error switching device: {str(e)}")


@router.post("/force-logout")
async def force_logout_old_device(user_id: int, db: Session = Depends(get_db)):
    """
    Force logout from old device (emergency use)
    """
    try:
        active_sessions = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).all()

        for session in active_sessions:
            session.is_active = False
            session.logged_out_at = datetime.utcnow()
            session.logout_reason = "force_logout"

            # Notify device
            device = db.query(Device).filter(Device.id == session.device_id).first()
            if device and device.fcm_token:
                await send_push_notification(
                    device_token=device.fcm_token,
                    title="🚨 Security Alert",
                    body="You have been logged out for security reasons.",
                    data={
                        "type": "force_logout",
                        "reason": "security"
                    }
                )

        db.commit()

        return {
            "success": True,
            "message": f"Logged out {len(active_sessions)} active session(s)",
            "sessions_terminated": len(active_sessions)
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error forcing logout: {str(e)}")


@router.post("/register-device")
async def register_device_for_push(
    user_id: int,
    device_id: str,
    fcm_token: str,
    platform: str,
    db: Session = Depends(get_db)
):
    """
    Register or update device for push notifications
    """
    try:
        device = db.query(Device).filter(Device.device_id == device_id).first()

        if device:
            # Update existing device
            device.fcm_token = fcm_token
            device.platform = platform
            device.updated_at = datetime.utcnow()
        else:
            # Create new device
            device = Device(
                device_id=device_id,
                user_id=user_id,
                fcm_token=fcm_token,
                platform=platform,
                device_model="Unknown",
                created_at=datetime.utcnow()
            )
            db.add(device)

        db.commit()

        return {
            "success": True,
            "message": "Device registered successfully",
            "device_id": device_id
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error registering device: {str(e)}")

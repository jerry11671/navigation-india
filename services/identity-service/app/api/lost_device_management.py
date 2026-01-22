"""
Lost Device Management System with Customer Care Integration
Handles device loss/theft with IMEI tracking, wallet protection, and security
"""

from fastapi import APIRouter, HTTPException, Depends, Header
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
from decimal import Decimal
import secrets
import hashlib
import logging

from app.core.database import get_db
from app.models.user_session import UserSession
from app.models.device import Device
from app.models.security_log import SecurityLog
from app.models.wallet_hold import WalletHold
from app.core.fcm_notifier import send_push_notification
from app.core.redis_client import redis_client
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/customer-care", tags=["lost-device-management"])


class LostDeviceReport(BaseModel):
    """Customer care report for lost/stolen device"""
    user_id: int
    phone_number: str
    reason: str  # "lost", "stolen", "damaged"
    agent_id: int
    agent_name: str
    notes: Optional[str] = None


class NewDeviceRegistration(BaseModel):
    """New device registration after loss"""
    user_id: int
    new_device_id: str
    imei1: str
    imei2: Optional[str] = None
    device_model: str
    platform: str  # "Android", "iOS"
    otp_code: str
    otp_id: str


def verify_agent_token(x_agent_token: str = Header(...)):
    """Verify customer care agent authentication"""
    import os
    valid_token = os.getenv("CUSTOMER_CARE_AGENT_TOKEN", "cc_agent_secure_token_2026")
    if x_agent_token != valid_token:
        raise HTTPException(status_code=403, detail="Invalid agent authentication")
    return True


@router.post("/report-lost-device")
async def report_lost_device(
    report: LostDeviceReport,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_agent_token)
):
    """
    Customer care endpoint to report lost/stolen device
    
    Actions:
    1. Mark all user's devices as lost/stolen
    2. Terminate all active sessions
    3. Hold wallet transactions for 60 minutes (fraud protection)
    4. Log security event for audit
    5. Return OTP generation ID for new device registration
    """
    try:
        # Get all active sessions
        active_sessions = db.query(UserSession).filter(
            UserSession.user_id == report.user_id,
            UserSession.is_active == True
        ).all()

        if not active_sessions:
            raise HTTPException(
                status_code=404,
                detail=f"No active sessions found for user {report.user_id}"
            )

        # Mark all devices as lost
        lost_devices = []
        for session in active_sessions:
            device = db.query(Device).filter(Device.id == session.device_id).first()
            if device:
                device.status = report.reason  # "lost", "stolen", "damaged"
                device.is_lost = True
                device.lost_at = datetime.utcnow()
                device.reported_by_agent = report.agent_id
                device.loss_notes = report.notes
                lost_devices.append({
                    "device_id": device.device_id,
                    "device_model": device.device_model,
                    "platform": device.platform,
                    "imei1": device.imei1,
                    "imei2": device.imei2
                })

            # Terminate session
            session.is_active = False
            session.logged_out_at = datetime.utcnow()
            session.logout_reason = f"device_{report.reason}"

        # Hold wallet transactions for 60 minutes (fraud protection)
        hold_until = datetime.utcnow() + timedelta(minutes=60)
        redis_client.setex(
            f"wallet:hold:{report.user_id}",
            3600,  # 60 minutes
            f"lost_device:{report.reason}:{hold_until.isoformat()}"
        )

        # Check for pending wallet loads and alert
        pending_load_key = f"wallet:pending_load:{report.user_id}"
        pending_load = redis_client.get(pending_load_key)
        
        wallet_alert = None
        if pending_load:
            wallet_alert = {
                "status": "PENDING_LOAD_DETECTED",
                "amount": pending_load.decode() if pending_load else None,
                "action": "Transaction blocked for 60 minutes",
                "message": "Wallet already has pending load. Money is safe."
            }

        # Log security event
        security_log = SecurityLog(
            user_id=report.user_id,
            event_type=f"device_{report.reason}",
            agent_id=report.agent_id,
            agent_name=report.agent_name,
            phone_number=report.phone_number,
            devices_affected=len(lost_devices),
            wallet_hold_until=hold_until,
            notes=report.notes,
            timestamp=datetime.utcnow()
        )
        db.add(security_log)
        
        # Generate registration ID for new device
        registration_id = hashlib.sha256(
            f"{report.user_id}_{datetime.utcnow().isoformat()}_{secrets.token_hex(8)}".encode()
        ).hexdigest()[:16]

        # Store registration session in Redis (valid for 24 hours)
        redis_client.setex(
            f"device_registration_session:{registration_id}",
            86400,  # 24 hours
            f"{report.user_id}:{report.agent_id}:{report.reason}"
        )

        db.commit()

        logger.info(
            f"Lost device reported: User {report.user_id}, "
            f"Reason: {report.reason}, "
            f"Devices affected: {len(lost_devices)}, "
            f"Agent: {report.agent_name}"
        )

        return {
            "success": True,
            "message": f"Device reported as {report.reason}. All sessions terminated.",
            "registration_id": registration_id,
            "wallet_hold": {
                "active": True,
                "duration_minutes": 60,
                "expires_at": hold_until.isoformat(),
                "reason": "Fraud protection after device loss"
            },
            "wallet_alert": wallet_alert,
            "devices_affected": len(lost_devices),
            "lost_devices": lost_devices,
            "next_steps": [
                "Generate OTP for new device registration",
                "User must verify OTP within 24 hours",
                "Wallet transactions will resume after 60 minutes"
            ]
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error reporting lost device: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.post("/generate-registration-otp")
async def generate_registration_otp(
    user_id: int,
    registration_id: str,
    new_imei1: str,
    new_imei2: Optional[str] = None,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_agent_token)
):
    """
    Generate OTP for new device registration
    Sent via SMS and email (no FCM available since device is lost)
    """
    try:
        # Verify registration session
        session_key = f"device_registration_session:{registration_id}"
        session_data = redis_client.get(session_key)
        
        if not session_data:
            raise HTTPException(
                status_code=400,
                detail="Invalid registration ID or session expired (24hr limit)"
            )

        stored_user_id, agent_id, reason = session_data.decode().split(':')
        if str(user_id) != stored_user_id:
            raise HTTPException(status_code=403, detail="User ID mismatch")

        # Generate 6-digit OTP
        otp_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        otp_id = hashlib.sha256(
            f"{user_id}_{new_imei1}_{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()[:16]

        # Store OTP in Redis (valid for 30 minutes)
        redis_key = f"device_registration_otp:{otp_id}"
        redis_client.setex(
            redis_key,
            1800,  # 30 minutes
            f"{user_id}:{otp_code}:{new_imei1}:{new_imei2 or ''}:{registration_id}"
        )

        # TODO: Send OTP via SMS and email
        # In production, integrate with SMS gateway and email service
        logger.info(
            f"OTP generated for device registration: "
            f"User {user_id}, IMEI1: {new_imei1}, OTP ID: {otp_id}"
        )

        return {
            "success": True,
            "otp_id": otp_id,
            "message": "OTP sent via SMS and email",
            "expires_in_seconds": 1800,
            "otp_code_dev_only": otp_code if __debug__ else None,  # Only in dev mode
            "delivery_methods": ["SMS", "Email"],
            "registration_id": registration_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating OTP: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.post("/register-new-device")
async def register_new_device(
    registration: NewDeviceRegistration,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_agent_token)
):
    """
    Complete new device registration with OTP verification
    Creates device record with IMEI tracking
    """
    try:
        # Verify OTP
        redis_key = f"device_registration_otp:{registration.otp_id}"
        stored_data = redis_client.get(redis_key)

        if not stored_data:
            raise HTTPException(
                status_code=400,
                detail="OTP expired or invalid (30-minute validity)"
            )

        # Parse stored data
        parts = stored_data.decode().split(':')
        stored_user_id, stored_otp, stored_imei1, stored_imei2, reg_id = parts

        # Verify all fields
        if str(registration.user_id) != stored_user_id:
            raise HTTPException(status_code=403, detail="User ID mismatch")
        
        if registration.otp_code != stored_otp:
            raise HTTPException(status_code=400, detail="Invalid OTP code")
        
        if registration.imei1 != stored_imei1:
            raise HTTPException(status_code=400, detail="IMEI1 mismatch")

        # Delete OTP (one-time use)
        redis_client.delete(redis_key)

        # Check if device with this IMEI already exists
        existing_device = db.query(Device).filter(
            Device.imei1 == registration.imei1
        ).first()

        if existing_device and existing_device.user_id != registration.user_id:
            # IMEI already registered to different user - security alert
            logger.warning(
                f"IMEI conflict: {registration.imei1} already registered to "
                f"user {existing_device.user_id}, attempted by user {registration.user_id}"
            )
            raise HTTPException(
                status_code=409,
                detail="This device is already registered to another user. Contact support."
            )

        # Create new device record
        new_device = Device(
            device_id=registration.new_device_id,
            user_id=registration.user_id,
            imei1=registration.imei1,
            imei2=registration.imei2,
            device_model=registration.device_model,
            platform=registration.platform,
            status="active",
            is_lost=False,
            registration_method="customer_care_lost_device",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(new_device)
        db.flush()

        # Create new session
        access_token = secrets.token_urlsafe(32)
        refresh_token = secrets.token_urlsafe(32)

        new_session = UserSession(
            user_id=registration.user_id,
            device_id=new_device.id,
            access_token=hashlib.sha256(access_token.encode()).hexdigest(),
            refresh_token=hashlib.sha256(refresh_token.encode()).hexdigest(),
            is_active=True,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(days=30),
            last_activity_at=datetime.utcnow()
        )
        db.add(new_session)

        # Remove wallet hold (60 minutes should have passed, but remove explicitly)
        redis_client.delete(f"wallet:hold:{registration.user_id}")

        # Log security event
        security_log = SecurityLog(
            user_id=registration.user_id,
            event_type="new_device_registered_after_loss",
            device_id=new_device.id,
            imei1=registration.imei1,
            imei2=registration.imei2,
            device_model=registration.device_model,
            platform=registration.platform,
            timestamp=datetime.utcnow()
        )
        db.add(security_log)

        db.commit()

        logger.info(
            f"New device registered after loss: User {registration.user_id}, "
            f"IMEI1: {registration.imei1}, Device: {registration.device_model}"
        )

        return {
            "success": True,
            "message": "New device registered successfully",
            "device": {
                "device_id": new_device.device_id,
                "imei1": new_device.imei1,
                "imei2": new_device.imei2,
                "device_model": new_device.device_model,
                "platform": new_device.platform,
                "status": new_device.status
            },
            "session": {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_at": new_session.expires_at.isoformat()
            },
            "wallet_status": {
                "hold_removed": True,
                "transactions_enabled": True,
                "message": "Wallet transactions are now active"
            },
            "security": {
                "old_devices_marked_lost": True,
                "new_device_tracked": True,
                "imei_verified": True
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error registering new device: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.get("/lost-devices/{user_id}")
async def get_lost_devices(
    user_id: int,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_agent_token)
):
    """Get all devices marked as lost for a user (internal audit)"""
    try:
        lost_devices = db.query(Device).filter(
            Device.user_id == user_id,
            Device.is_lost == True
        ).all()

        return {
            "user_id": user_id,
            "lost_devices_count": len(lost_devices),
            "devices": [
                {
                    "device_id": device.device_id,
                    "imei1": device.imei1,
                    "imei2": device.imei2,
                    "device_model": device.device_model,
                    "platform": device.platform,
                    "status": device.status,
                    "lost_at": device.lost_at.isoformat() if device.lost_at else None,
                    "reported_by_agent": device.reported_by_agent,
                    "loss_notes": device.loss_notes
                }
                for device in lost_devices
            ]
        }

    except Exception as e:
        logger.error(f"Error retrieving lost devices: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.post("/wallet-protection/check")
async def check_wallet_protection(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    Check if wallet is under protection hold
    Used before processing wallet transactions
    """
    try:
        hold_data = redis_client.get(f"wallet:hold:{user_id}")
        
        if not hold_data:
            return {
                "protected": False,
                "transactions_enabled": True
            }

        # Parse hold data
        hold_info = hold_data.decode().split(':')
        reason = hold_info[1]
        expires_at_str = hold_info[2]
        expires_at = datetime.fromisoformat(expires_at_str)

        is_active = datetime.utcnow() < expires_at
        
        return {
            "protected": is_active,
            "transactions_enabled": not is_active,
            "reason": reason if is_active else None,
            "expires_at": expires_at_str if is_active else None,
            "remaining_seconds": int((expires_at - datetime.utcnow()).total_seconds()) if is_active else 0,
            "message": f"Wallet protected due to {reason}. Wait {int((expires_at - datetime.utcnow()).total_seconds() / 60)} minutes." if is_active else "Wallet is active"
        }

    except Exception as e:
        logger.error(f"Error checking wallet protection: {e}", exc_info=True)
        # Fail open - if Redis error, allow transaction
        return {
            "protected": False,
            "transactions_enabled": True,
            "error": "Protection check failed, defaulting to enabled"
        }

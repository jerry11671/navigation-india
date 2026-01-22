"""
DigiLocker Mandatory Integration Check
Blocks all BAU (Business As Usual) operations if DigiLocker is not properly configured
Sends push notifications to Admin Level 4 on integration failures
"""

from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta
import logging
import asyncio
import os
import httpx

logger = logging.getLogger(__name__)


class DigiLockerStatus:
    """Track DigiLocker integration health"""
    
    def __init__(self):
        self.is_configured = False
        self.last_check_time: Optional[datetime] = None
        self.last_error: Optional[str] = None
        self.failure_count = 0
        self.admin_notified = False
        
    def mark_success(self):
        """Mark successful DigiLocker check"""
        self.is_configured = True
        self.last_check_time = datetime.utcnow()
        self.last_error = None
        self.failure_count = 0
        self.admin_notified = False
        
    def mark_failure(self, error: str):
        """Mark failed DigiLocker check"""
        self.is_configured = False
        self.last_check_time = datetime.utcnow()
        self.last_error = error
        self.failure_count += 1


class DigiLockerMandatoryCheck:
    """
    Mandatory DigiLocker integration checker
    If DigiLocker is not working, block all Gold Premium operations
    """
    
    def __init__(self):
        self.status = DigiLockerStatus()
        self.check_interval_seconds = 300  # Check every 5 minutes
        self.admin_notification_url = os.getenv(
            "COMMUNICATIONS_SERVICE_URL",
            "http://communications-service:8010"
        )
        self.admin_level_4_tokens = self._get_admin_tokens()
        
    def _get_admin_tokens(self) -> list:
        """Get FCM tokens for Admin Level 4"""
        # In production, fetch from database
        # For now, use environment variable
        tokens_str = os.getenv("ADMIN_LEVEL_4_FCM_TOKENS", "")
        return [t.strip() for t in tokens_str.split(",") if t.strip()]
    
    async def check_digilocker_config(self) -> Tuple[bool, Optional[str]]:
        """
        Check if DigiLocker is properly configured
        Returns: (is_configured, error_message)
        """
        try:
            # Check environment variables
            client_id = os.getenv("DIGILOCKER_CLIENT_ID")
            client_secret = os.getenv("DIGILOCKER_CLIENT_SECRET")
            api_url = os.getenv("DIGILOCKER_API_URL", "https://api.digilocker.gov.in")
            
            if not client_id or client_id == "NOT_SET" or client_id.startswith("XXXX"):
                return False, "DIGILOCKER_CLIENT_ID not configured"
            
            if not client_secret or client_secret == "NOT_SET" or client_secret.startswith("XXXX"):
                return False, "DIGILOCKER_CLIENT_SECRET not configured"
            
            # Test DigiLocker API connectivity
            async with httpx.AsyncClient(timeout=10.0) as client:
                try:
                    # Ping DigiLocker API health endpoint
                    response = await client.get(f"{api_url}/public/oauth2/1/token")
                    
                    # We expect 400 (missing parameters) not connection error
                    # If we get any HTTP response, DigiLocker is reachable
                    if response.status_code in [400, 401, 403]:
                        # API is reachable (these are expected without auth)
                        logger.info("DigiLocker API is reachable")
                        return True, None
                    elif response.status_code >= 500:
                        return False, f"DigiLocker API server error: {response.status_code}"
                    else:
                        # Any other response means API is up
                        return True, None
                        
                except httpx.ConnectError:
                    return False, "Cannot connect to DigiLocker API (network error)"
                except httpx.TimeoutException:
                    return False, "DigiLocker API timeout (10s)"
                except Exception as e:
                    return False, f"DigiLocker API check failed: {str(e)}"
            
        except Exception as e:
            logger.error(f"DigiLocker config check error: {e}", exc_info=True)
            return False, f"Configuration check failed: {str(e)}"
    
    async def perform_health_check(self) -> Dict:
        """
        Perform complete DigiLocker health check
        Returns status and triggers admin notification if failed
        """
        is_configured, error = await self.check_digilocker_config()
        
        if is_configured:
            self.status.mark_success()
            logger.info("DigiLocker integration: HEALTHY")
            return {
                "status": "healthy",
                "is_configured": True,
                "last_check": self.status.last_check_time.isoformat(),
                "bau_allowed": True
            }
        else:
            self.status.mark_failure(error)
            logger.error(f"DigiLocker integration: FAILED - {error}")
            
            # Send admin notification if not already notified
            if not self.status.admin_notified:
                await self._notify_admins(error)
                self.status.admin_notified = True
            
            return {
                "status": "failed",
                "is_configured": False,
                "error": error,
                "last_check": self.status.last_check_time.isoformat(),
                "failure_count": self.status.failure_count,
                "bau_allowed": False,
                "blocked_operations": [
                    "Gold Premium applications",
                    "Vehicle document verification",
                    "Fitness certificate checks",
                    "RC validation",
                    "Insurance verification"
                ]
            }
    
    async def _notify_admins(self, error: str):
        """Send push notification to Admin Level 4 about DigiLocker failure"""
        try:
            if not self.admin_level_4_tokens:
                logger.warning("No Admin Level 4 FCM tokens configured")
                return
            
            notification_payload = {
                "title": "🚨 CRITICAL: DigiLocker Integration Down",
                "body": f"DigiLocker is not working. Gold Premium operations blocked. Error: {error}",
                "data": {
                    "type": "digilocker_failure",
                    "severity": "critical",
                    "error": error,
                    "failure_count": self.status.failure_count,
                    "timestamp": datetime.utcnow().isoformat(),
                    "action_required": "Configure DigiLocker API credentials immediately",
                    "blocked_operations": "Gold Premium, Vehicle Verification"
                },
                "priority": "high",
                "sound": "critical_alert.mp3"
            }
            
            # Send to all Admin Level 4 devices
            async with httpx.AsyncClient(timeout=5.0) as client:
                for fcm_token in self.admin_level_4_tokens:
                    try:
                        response = await client.post(
                            f"{self.admin_notification_url}/push/send",
                            json={
                                "device_token": fcm_token,
                                **notification_payload
                            }
                        )
                        if response.status_code == 200:
                            logger.info(f"Admin notified about DigiLocker failure")
                        else:
                            logger.error(f"Failed to notify admin: {response.status_code}")
                    except Exception as e:
                        logger.error(f"Error sending admin notification: {e}")
            
            # Also log to database for audit
            await self._log_critical_event(error)
            
        except Exception as e:
            logger.error(f"Error notifying admins: {e}", exc_info=True)
    
    async def _log_critical_event(self, error: str):
        """Log critical event to database"""
        try:
            from app.models.system_alert import SystemAlert
            from app.core.database import get_db
            
            db = next(get_db())
            alert = SystemAlert(
                alert_type="digilocker_integration_failure",
                severity="critical",
                message=f"DigiLocker integration failed: {error}",
                failure_count=self.status.failure_count,
                notified_admins=True,
                created_at=datetime.utcnow()
            )
            db.add(alert)
            db.commit()
            logger.info("Critical event logged to database")
        except Exception as e:
            logger.error(f"Error logging critical event: {e}")
    
    def is_bau_allowed(self) -> Tuple[bool, Optional[str]]:
        """
        Check if Business As Usual operations are allowed
        Returns: (allowed, block_reason)
        """
        if not self.status.is_configured:
            return False, f"DigiLocker integration not configured: {self.status.last_error}"
        
        # Check if last check was too long ago (stale)
        if self.status.last_check_time:
            time_since_check = datetime.utcnow() - self.status.last_check_time
            if time_since_check > timedelta(minutes=10):
                return False, "DigiLocker health check is stale (>10 minutes)"
        
        return True, None
    
    async def start_background_checker(self):
        """
        Start background task to continuously check DigiLocker
        Runs every 5 minutes
        """
        logger.info("Starting DigiLocker background checker")
        
        while True:
            try:
                await self.perform_health_check()
                await asyncio.sleep(self.check_interval_seconds)
            except Exception as e:
                logger.error(f"Background checker error: {e}", exc_info=True)
                await asyncio.sleep(60)  # Wait 1 minute on error


# Global instance
_digilocker_checker: Optional[DigiLockerMandatoryCheck] = None


def get_digilocker_checker() -> DigiLockerMandatoryCheck:
    """Get global DigiLocker checker instance"""
    global _digilocker_checker
    if _digilocker_checker is None:
        _digilocker_checker = DigiLockerMandatoryCheck()
    return _digilocker_checker


async def check_digilocker_before_operation(operation_name: str) -> None:
    """
    Middleware to check DigiLocker before any Gold Premium operation
    Raises HTTPException if DigiLocker is not configured
    """
    from fastapi import HTTPException
    
    checker = get_digilocker_checker()
    allowed, reason = checker.is_bau_allowed()
    
    if not allowed:
        logger.error(
            f"Operation blocked: {operation_name} - DigiLocker not configured"
        )
        raise HTTPException(
            status_code=503,
            detail={
                "error": "SERVICE_UNAVAILABLE",
                "message": "DigiLocker integration is not configured. Gold Premium operations are blocked.",
                "reason": reason,
                "operation": operation_name,
                "admin_notified": checker.status.admin_notified,
                "contact": "Please contact Admin Level 4 immediately"
            }
        )


# Decorator for endpoints requiring DigiLocker
def requires_digilocker(func):
    """Decorator to enforce DigiLocker check on endpoints"""
    async def wrapper(*args, **kwargs):
        await check_digilocker_before_operation(func.__name__)
        return await func(*args, **kwargs)
    return wrapper


# Example usage in FastAPI endpoint
"""
from app.core.digilocker_mandatory_check import requires_digilocker

@router.post("/gold-premium/apply")
@requires_digilocker
async def apply_for_gold_premium(application: GoldPremiumApplication):
    # This will only execute if DigiLocker is configured
    # Otherwise, 503 error with admin notification
    ...
"""


# Startup function for FastAPI app
async def initialize_digilocker_checker():
    """
    Initialize DigiLocker checker on app startup
    Add to FastAPI lifespan events
    """
    checker = get_digilocker_checker()
    
    # Perform initial check
    status = await checker.perform_health_check()
    
    if not status["is_configured"]:
        logger.critical(
            "🚨 CRITICAL: DigiLocker NOT CONFIGURED - Gold Premium operations BLOCKED"
        )
        logger.critical(f"Error: {status.get('error')}")
        logger.critical("Admin Level 4 has been notified via push notification")
    else:
        logger.info("✅ DigiLocker integration: HEALTHY")
    
    # Start background checker
    asyncio.create_task(checker.start_background_checker())
    
    return checker


# Example integration in main.py
"""
from app.core.digilocker_mandatory_check import initialize_digilocker_checker

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    digilocker_checker = await initialize_digilocker_checker()
    yield
    # Shutdown
    pass

app = FastAPI(lifespan=lifespan)
"""

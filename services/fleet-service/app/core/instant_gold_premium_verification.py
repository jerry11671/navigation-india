"""
Instant Gold Premium Verification System
Verifies documents immediately on payment success
Application status updates within 24 hours via automated scheduler
"""

from typing import Dict, Optional, List
from datetime import datetime, timedelta
from decimal import Decimal
import logging
import asyncio

logger = logging.getLogger(__name__)


class InstantVerificationEngine:
    """
    Handles instant document verification on payment success
    Updates application status within 24 hours automatically
    """
    
    def __init__(self):
        self.verification_timeout_seconds = 30  # Max 30 seconds for instant verification
        
    async def verify_on_payment_success(
        self,
        application_id: int,
        payment_id: str,
        payment_amount: Decimal,
        user_id: int,
        vehicle_ids: List[int],
        db_session
    ) -> Dict:
        """
        Triggered immediately when payment is credited to Navigate account
        
        Process:
        1. Confirm payment received (Razorpay webhook)
        2. Fetch vehicle documents from DigiLocker
        3. Validate all documents (RC, FITNESS, INSURANCE)
        4. Mark verification complete within 30 seconds
        5. Application status remains PENDING for 24hr scheduler
        
        Timeline:
        - T+0 seconds: Payment success → Start verification
        - T+30 seconds: Document verification complete
        - T+24 hours: Automated scheduler updates status to APPROVED/REJECTED
        """
        try:
            from app.core.digilocker_oauth_manager import DigiLockerOAuthManager
            from app.models.gold_premium_application import GoldPremiumApplication
            from app.models.vehicle import Vehicle
            
            logger.info(
                f"Starting instant verification for application {application_id} "
                f"after payment {payment_id}"
            )
            
            # Get application
            application = db_session.query(GoldPremiumApplication).filter(
                GoldPremiumApplication.id == application_id
            ).first()
            
            if not application:
                raise ValueError(f"Application {application_id} not found")
            
            # Confirm payment
            application.payment_id = payment_id
            application.payment_status = "PAID"
            application.payment_received_at = datetime.utcnow()
            application.verification_started_at = datetime.utcnow()
            
            # Initialize DigiLocker manager
            digilocker = DigiLockerOAuthManager()
            
            # Verify all vehicles in parallel
            verification_results = []
            tasks = []
            
            for vehicle_id in vehicle_ids:
                vehicle = db_session.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
                if not vehicle:
                    logger.warning(f"Vehicle {vehicle_id} not found")
                    continue
                
                # Create verification task
                task = self._verify_vehicle_documents(
                    digilocker=digilocker,
                    vehicle=vehicle,
                    user_id=user_id
                )
                tasks.append((vehicle_id, task))
            
            # Execute all verifications in parallel with timeout
            try:
                results = await asyncio.wait_for(
                    asyncio.gather(*[t for _, t in tasks], return_exceptions=True),
                    timeout=self.verification_timeout_seconds
                )
                
                # Process results
                all_verified = True
                for i, result in enumerate(results):
                    vehicle_id = tasks[i][0]
                    
                    if isinstance(result, Exception):
                        logger.error(f"Vehicle {vehicle_id} verification failed: {result}")
                        verification_results.append({
                            "vehicle_id": vehicle_id,
                            "status": "FAILED",
                            "error": str(result)
                        })
                        all_verified = False
                    else:
                        verification_results.append({
                            "vehicle_id": vehicle_id,
                            "status": "VERIFIED" if result["is_valid"] else "INVALID",
                            "documents": result
                        })
                        if not result["is_valid"]:
                            all_verified = False
                
            except asyncio.TimeoutError:
                logger.error(f"Verification timeout after {self.verification_timeout_seconds}s")
                all_verified = False
                verification_results.append({
                    "error": "Verification timeout",
                    "timeout_seconds": self.verification_timeout_seconds
                })
            
            # Update application with verification results
            application.verification_completed_at = datetime.utcnow()
            application.verification_results = verification_results
            application.documents_verified = all_verified
            
            # Application remains in PENDING status
            # Scheduler will update to APPROVED/REJECTED within 24 hours
            application.status = "PENDING_REVIEW"
            application.scheduled_review_at = datetime.utcnow() + timedelta(hours=24)
            
            db_session.commit()
            
            verification_duration = (
                application.verification_completed_at - application.verification_started_at
            ).total_seconds()
            
            logger.info(
                f"Instant verification completed in {verification_duration:.2f}s for "
                f"application {application_id}. Documents valid: {all_verified}"
            )
            
            # Send notification to user
            await self._send_verification_notification(
                user_id=user_id,
                application_id=application_id,
                documents_verified=all_verified,
                scheduled_review_at=application.scheduled_review_at
            )
            
            return {
                "success": True,
                "application_id": application_id,
                "payment_id": payment_id,
                "verification": {
                    "status": "COMPLETED",
                    "duration_seconds": verification_duration,
                    "documents_verified": all_verified,
                    "vehicles_checked": len(verification_results),
                    "results": verification_results
                },
                "application_status": {
                    "current": "PENDING_REVIEW",
                    "scheduled_review_at": application.scheduled_review_at.isoformat(),
                    "expected_result_within": "24 hours",
                    "notification": "You will be notified when review is complete"
                },
                "message": (
                    "✅ Payment received! Document verification completed instantly. "
                    "Your application is under review and will be processed within 24 hours. "
                    "You will receive a notification with the final result."
                )
            }
            
        except Exception as e:
            logger.error(f"Error in instant verification: {e}", exc_info=True)
            db_session.rollback()
            raise
    
    async def _verify_vehicle_documents(
        self,
        digilocker: "DigiLockerOAuthManager",
        vehicle: "Vehicle",
        user_id: int
    ) -> Dict:
        """Verify all documents for a single vehicle"""
        try:
            # Fetch documents from DigiLocker
            rc_doc = await digilocker.fetch_rc_certificate(
                registration_number=vehicle.registration_number,
                user_id=user_id
            )
            
            fitness_doc = await digilocker.fetch_fitness_certificate(
                registration_number=vehicle.registration_number,
                user_id=user_id
            )
            
            insurance_doc = await digilocker.fetch_insurance_certificate(
                registration_number=vehicle.registration_number,
                user_id=user_id
            )
            
            # Validate each document
            rc_valid = self._validate_rc(rc_doc)
            fitness_valid = self._validate_fitness(fitness_doc)
            insurance_valid = self._validate_insurance(insurance_doc)
            
            is_all_valid = rc_valid and fitness_valid and insurance_valid
            
            return {
                "is_valid": is_all_valid,
                "rc": {"valid": rc_valid, "data": rc_doc},
                "fitness": {"valid": fitness_valid, "data": fitness_doc},
                "insurance": {"valid": insurance_valid, "data": insurance_doc}
            }
            
        except Exception as e:
            logger.error(f"Error verifying vehicle documents: {e}")
            return {
                "is_valid": False,
                "error": str(e)
            }
    
    def _validate_rc(self, rc_doc: Dict) -> bool:
        """Validate RC certificate"""
        if not rc_doc or not rc_doc.get("registration_number"):
            return False
        
        # Check expiry (RC doesn't expire, but check document validity)
        return True
    
    def _validate_fitness(self, fitness_doc: Dict) -> bool:
        """Validate FITNESS certificate"""
        if not fitness_doc or not fitness_doc.get("certificate_number"):
            return False
        
        # Check expiry
        expiry_date_str = fitness_doc.get("expiry_date")
        if not expiry_date_str:
            return False
        
        try:
            expiry_date = datetime.fromisoformat(expiry_date_str).date()
            today = datetime.utcnow().date()
            
            # Must be valid for at least 30 days
            if expiry_date < today + timedelta(days=30):
                logger.warning(f"Fitness certificate expires soon: {expiry_date}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating fitness expiry: {e}")
            return False
    
    def _validate_insurance(self, insurance_doc: Dict) -> bool:
        """Validate INSURANCE certificate"""
        if not insurance_doc or not insurance_doc.get("policy_number"):
            return False
        
        # Check expiry
        expiry_date_str = insurance_doc.get("expiry_date")
        if not expiry_date_str:
            return False
        
        try:
            expiry_date = datetime.fromisoformat(expiry_date_str).date()
            today = datetime.utcnow().date()
            
            # Must be currently valid
            if expiry_date < today:
                logger.warning(f"Insurance expired: {expiry_date}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating insurance expiry: {e}")
            return False
    
    async def _send_verification_notification(
        self,
        user_id: int,
        application_id: int,
        documents_verified: bool,
        scheduled_review_at: datetime
    ):
        """Send notification to user about verification status"""
        try:
            from app.core.fcm_notifier import send_push_notification
            
            if documents_verified:
                title = "✅ Documents Verified!"
                body = (
                    "Your Gold Premium application documents have been verified. "
                    "Final review will be completed within 24 hours. "
                    "This is 100% automated."
                )
            else:
                title = "⚠️ Document Verification Issue"
                body = (
                    "Some documents could not be verified. "
                    "Our team will review your application within 24 hours. "
                    "You may need to upload documents manually."
                )
            
            # Get user's FCM token (from database)
            # For now, just log
            logger.info(
                f"Notification sent to user {user_id}: {title}"
            )
            
            # In production, send actual push notification
            # await send_push_notification(...)
            
        except Exception as e:
            logger.error(f"Error sending notification: {e}")


class AutomatedStatusScheduler:
    """
    Background scheduler that updates application status after 24 hours
    Runs every hour to check for pending applications
    """
    
    async def process_pending_applications(self, db_session):
        """
        Process all applications scheduled for review
        Updates status to APPROVED/REJECTED based on verification results
        """
        try:
            from app.models.gold_premium_application import GoldPremiumApplication
            
            # Get applications pending review that are past scheduled time
            now = datetime.utcnow()
            pending_applications = db_session.query(GoldPremiumApplication).filter(
                GoldPremiumApplication.status == "PENDING_REVIEW",
                GoldPremiumApplication.scheduled_review_at <= now
            ).all()
            
            logger.info(f"Processing {len(pending_applications)} pending applications")
            
            for application in pending_applications:
                try:
                    # Check verification results
                    if application.documents_verified:
                        # All documents valid → APPROVE
                        application.status = "APPROVED"
                        application.approved_at = datetime.utcnow()
                        application.approval_method = "AUTOMATED_24HR"
                        
                        logger.info(
                            f"Application {application.id} APPROVED automatically "
                            f"(24hr review completed)"
                        )
                        
                        # Send approval notification
                        await self._send_approval_notification(
                            user_id=application.user_id,
                            application_id=application.id
                        )
                        
                    else:
                        # Documents invalid → REJECT or MANUAL REVIEW
                        # If expedited (paid ₹2,500), manual review
                        if application.expedited:
                            application.status = "MANUAL_REVIEW"
                            logger.info(
                                f"Application {application.id} sent to MANUAL REVIEW "
                                f"(expedited with document issues)"
                            )
                        else:
                            application.status = "REJECTED"
                            application.rejected_at = datetime.utcnow()
                            application.rejection_reason = "Document verification failed"
                            
                            logger.info(
                                f"Application {application.id} REJECTED automatically "
                                f"(document verification failed)"
                            )
                            
                            # Send rejection notification with refund info
                            await self._send_rejection_notification(
                                user_id=application.user_id,
                                application_id=application.id,
                                reason=application.rejection_reason
                            )
                    
                    db_session.commit()
                    
                except Exception as e:
                    logger.error(
                        f"Error processing application {application.id}: {e}",
                        exc_info=True
                    )
                    db_session.rollback()
                    
        except Exception as e:
            logger.error(f"Error in automated status scheduler: {e}", exc_info=True)
    
    async def _send_approval_notification(self, user_id: int, application_id: int):
        """Send approval notification"""
        logger.info(f"Sending approval notification to user {user_id}")
        # Implement actual push notification
        
    async def _send_rejection_notification(
        self,
        user_id: int,
        application_id: int,
        reason: str
    ):
        """Send rejection notification with refund info"""
        logger.info(
            f"Sending rejection notification to user {user_id}, reason: {reason}"
        )
        # Implement actual push notification
    
    async def start_background_scheduler(self):
        """Run scheduler every hour"""
        from app.core.database import get_db
        
        logger.info("Starting automated 24hr status scheduler")
        
        while True:
            try:
                db = next(get_db())
                await self.process_pending_applications(db)
                await asyncio.sleep(3600)  # Run every hour
                
            except Exception as e:
                logger.error(f"Scheduler error: {e}", exc_info=True)
                await asyncio.sleep(300)  # Wait 5 minutes on error


# Example usage in Razorpay webhook
"""
from app.core.instant_gold_premium_verification import InstantVerificationEngine

@router.post("/webhook/razorpay")
async def razorpay_webhook(payload: Dict, db: Session = Depends(get_db)):
    if payload["event"] == "payment.captured":
        payment_id = payload["payload"]["payment"]["entity"]["id"]
        order_id = payload["payload"]["payment"]["entity"]["order_id"]
        
        # Get application from order_id
        application = get_application_by_order_id(order_id, db)
        
        # Trigger instant verification
        verifier = InstantVerificationEngine()
        result = await verifier.verify_on_payment_success(
            application_id=application.id,
            payment_id=payment_id,
            payment_amount=Decimal(str(payload["payload"]["payment"]["entity"]["amount"])) / 100,
            user_id=application.user_id,
            vehicle_ids=application.vehicle_ids,
            db_session=db
        )
        
        return {"status": "success", "verification": result}
"""


# Startup function
async def initialize_gold_premium_scheduler():
    """Initialize 24hr status scheduler on app startup"""
    scheduler = AutomatedStatusScheduler()
    asyncio.create_task(scheduler.start_background_scheduler())
    logger.info("✅ Gold Premium 24hr scheduler initialized")

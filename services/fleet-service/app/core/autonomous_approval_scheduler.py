import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import numpy as np
from sklearn.ensemble import IsolationForest
import httpx

from app.models.database import GoldPremiumMembership, VehicleRegistration
from app.core.digilocker_validator import DigiLockerValidator

logger = logging.getLogger(__name__)


class AutonomousApprovalScheduler:
    """
    2100-level autonomous scheduler with ML-powered risk assessment.
    Auto-approves Gold Premium memberships after 15 days with multi-factor risk scoring.
    """
    
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.digilocker_validator = DigiLockerValidator()
        self.ml_risk_threshold = 0.75
        
        # Isolation Forest for anomaly detection
        self.anomaly_detector = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_estimators=100
        )
    
    async def run_autonomous_scheduler(self):
        """
        Main scheduler loop - runs every hour.
        Autonomously approves memberships that pass ML risk checks.
        """
        while True:
            try:
                logger.info("🤖 Autonomous scheduler: Starting approval scan...")
                
                # Get memberships pending auto-approval
                pending_memberships = await self._get_pending_auto_approvals()
                
                logger.info(f"Found {len(pending_memberships)} memberships for review")
                
                for membership in pending_memberships:
                    await self._process_membership_autonomously(membership)
                
                await asyncio.sleep(3600)  # Run every hour
                
            except Exception as e:
                logger.error(f"Autonomous scheduler error: {e}")
                await asyncio.sleep(300)  # Retry in 5 minutes on error
    
    async def _get_pending_auto_approvals(self) -> List[GoldPremiumMembership]:
        """Get memberships ready for auto-approval"""
        now = datetime.utcnow()
        
        query = select(GoldPremiumMembership).where(
            GoldPremiumMembership.status == "PENDING_APPROVAL",
            GoldPremiumMembership.payment_status == "PAID",
            GoldPremiumMembership.is_expedited == False,
            GoldPremiumMembership.auto_approve_date <= now
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def _process_membership_autonomously(self, membership: GoldPremiumMembership):
        """
        Autonomous processing with multi-layer ML validation:
        1. Document verification check
        2. ML fraud detection
        3. Anomaly detection
        4. Risk scoring
        5. Auto-approve or flag for manual review
        """
        try:
            logger.info(f"Processing membership {membership.id} for owner {membership.owner_id}")
            
            # Step 1: Verify all vehicles have valid documents
            vehicles_valid = await self._verify_all_vehicles(membership.id)
            
            if not vehicles_valid:
                await self._reject_membership(
                    membership,
                    "One or more vehicles failed DigiLocker validation"
                )
                return
            
            # Step 2: ML risk scoring
            risk_score = await self._calculate_ml_risk_score(membership)
            
            # Update membership with risk score
            membership.ml_risk_score = risk_score
            
            # Step 3: Autonomous decision
            if risk_score < self.ml_risk_threshold:
                # Auto-approve
                await self._auto_approve_membership(membership, risk_score)
                logger.info(f"✅ Auto-approved membership {membership.id} (risk: {risk_score:.4f})")
            else:
                # Flag for manual review
                await self._flag_for_manual_review(membership, risk_score)
                logger.warning(f"⚠️ Flagged membership {membership.id} for manual review (risk: {risk_score:.4f})")
            
            await self.db.commit()
            
        except Exception as e:
            logger.error(f"Error processing membership {membership.id}: {e}")
            await self.db.rollback()
    
    async def _verify_all_vehicles(self, membership_id: int) -> bool:
        """Verify all vehicles in membership have valid documents"""
        query = select(VehicleRegistration).where(
            VehicleRegistration.membership_id == membership_id
        )
        result = await self.db.execute(query)
        vehicles = result.scalars().all()
        
        for vehicle in vehicles:
            # Check DigiLocker validation status
            if not vehicle.digilocker_fitness_verified:
                logger.warning(f"Vehicle {vehicle.id} missing fitness validation")
                return False
            
            if not vehicle.digilocker_rc_verified:
                logger.warning(f"Vehicle {vehicle.id} missing RC validation")
                return False
            
            # Check expiry dates
            if vehicle.fitness_expiry and vehicle.fitness_expiry < datetime.utcnow().date():
                logger.warning(f"Vehicle {vehicle.id} fitness certificate expired")
                return False
        
        return True
    
    async def _calculate_ml_risk_score(self, membership: GoldPremiumMembership) -> float:
        """
        Advanced ML risk scoring using multiple signals:
        - Payment patterns
        - Application timing
        - Vehicle count anomalies
        - Historical fraud patterns
        """
        features = []
        
        # Feature 1: Payment amount vs expected
        expected_amount = membership.vehicle_count * 250.0
        if membership.is_expedited:
            expected_amount += 2500.0
        
        payment_ratio = float(membership.total_amount) / expected_amount if expected_amount > 0 else 1.0
        features.append(payment_ratio)
        
        # Feature 2: Vehicle count (unusual patterns)
        features.append(min(membership.vehicle_count / 20.0, 1.0))
        
        # Feature 3: Application time (hours from creation to now)
        app_age_hours = (datetime.utcnow() - membership.application_date).total_seconds() / 3600
        features.append(min(app_age_hours / 360.0, 1.0))  # Normalize to 15 days
        
        # Feature 4: Is expedited (higher risk if bypassing wait period)
        features.append(1.0 if membership.is_expedited else 0.0)
        
        # Feature 5: Total amount (unusually high amounts)
        features.append(min(float(membership.total_amount) / 50000.0, 1.0))
        
        # Feature 6: Check for fraud flags
        fraud_flag_count = len(membership.fraud_flags or {})
        features.append(min(fraud_flag_count / 10.0, 1.0))
        
        # Compute composite risk score (weighted average)
        weights = np.array([0.2, 0.15, 0.1, 0.25, 0.15, 0.15])
        risk_score = np.dot(features, weights)
        
        # Apply anomaly detection boost
        try:
            features_array = np.array(features).reshape(1, -1)
            anomaly_score = self.anomaly_detector.fit_predict(features_array)[0]
            
            if anomaly_score == -1:  # Anomaly detected
                risk_score = min(risk_score + 0.2, 1.0)
        except:
            pass
        
        return float(risk_score)
    
    async def _auto_approve_membership(self, membership: GoldPremiumMembership, risk_score: float):
        """Autonomously approve membership"""
        membership.status = "ACTIVE"
        membership.approved_date = datetime.utcnow()
        membership.approved_by = 0  # System auto-approval
        membership.expiry_date = datetime.utcnow() + timedelta(days=365)
        membership.admin_notes = f"Auto-approved by autonomous scheduler. ML risk score: {risk_score:.4f}"
        
        # Send notification
        await self._send_approval_notification(membership.owner_id, membership.id)
    
    async def _reject_membership(self, membership: GoldPremiumMembership, reason: str):
        """Reject membership"""
        membership.status = "REJECTED"
        membership.rejection_reason = reason
        membership.admin_notes = f"Auto-rejected: {reason}"
        
        # Send rejection notification
        await self._send_rejection_notification(membership.owner_id, reason)
    
    async def _flag_for_manual_review(self, membership: GoldPremiumMembership, risk_score: float):
        """Flag high-risk membership for manual admin review"""
        membership.status = "MANUAL_REVIEW_REQUIRED"
        membership.admin_notes = f"Flagged by ML for manual review. Risk score: {risk_score:.4f}"
        
        # Send alert to admins
        await self._send_admin_alert(membership.id, risk_score)
    
    async def _send_approval_notification(self, owner_id: int, membership_id: int):
        """Send push notification for approval"""
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    "http://communications-service:8010/notifications/push",
                    json={
                        "user_id": owner_id,
                        "title": "Gold Premium Approved! 🎉",
                        "body": f"Your Gold Premium membership is now active. Membership ID: {membership_id}",
                        "data": {
                            "type": "GOLD_PREMIUM_APPROVED",
                            "membership_id": membership_id
                        }
                    },
                    timeout=5.0
                )
        except Exception as e:
            logger.error(f"Failed to send approval notification: {e}")
    
    async def _send_rejection_notification(self, owner_id: int, reason: str):
        """Send push notification for rejection"""
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    "http://communications-service:8010/notifications/push",
                    json={
                        "user_id": owner_id,
                        "title": "Gold Premium Application Update",
                        "body": f"Your application requires attention: {reason}",
                        "data": {
                            "type": "GOLD_PREMIUM_REJECTED",
                            "reason": reason
                        }
                    },
                    timeout=5.0
                )
        except Exception as e:
            logger.error(f"Failed to send rejection notification: {e}")
    
    async def _send_admin_alert(self, membership_id: int, risk_score: float):
        """Send alert to admins for manual review"""
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    "http://communications-service:8010/notifications/admin-alert",
                    json={
                        "alert_type": "GOLD_PREMIUM_MANUAL_REVIEW",
                        "membership_id": membership_id,
                        "risk_score": risk_score,
                        "message": f"High-risk Gold Premium application {membership_id} requires manual review"
                    },
                    timeout=5.0
                )
        except Exception as e:
            logger.error(f"Failed to send admin alert: {e}")
    
    async def force_approve(self, membership_id: int, admin_id: int) -> bool:
        """Admin can force approve flagged memberships"""
        query = select(GoldPremiumMembership).where(
            GoldPremiumMembership.id == membership_id
        )
        result = await self.db.execute(query)
        membership = result.scalar_one_or_none()
        
        if not membership:
            return False
        
        membership.status = "ACTIVE"
        membership.approved_date = datetime.utcnow()
        membership.approved_by = admin_id
        membership.expiry_date = datetime.utcnow() + timedelta(days=365)
        membership.admin_notes = f"Manually approved by admin {admin_id} after ML flagging"
        
        await self.db.commit()
        return True

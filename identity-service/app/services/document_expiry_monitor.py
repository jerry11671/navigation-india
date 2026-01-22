"""
Document Expiry Monitoring Service

CLO Responsibility: Ensure legal compliance - no expired documents
CHRO Responsibility: Driver lifecycle management
CDO Responsibility: Data-driven expiry predictions

Features:
- Daily expiry checks
- 30/15/7/3/1 day reminders
- Automatic suspension on expiry
- Grace period handling
- Batch processing for scale
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import redis.asyncio as redis
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.driver_verification import (
    DriverDocument,
    DriverVerificationStatus,
    DocumentExpiryQueue,
    DriverVerificationAudit,
)


class DocumentExpiryMonitor:
    """
    Monitors document expiry and triggers automated actions.
    
    CLO: Ensures no driver operates with expired documents
    CHRO: Manages driver suspension/reactivation workflow
    """
    
    REMINDER_DAYS = [30, 15, 7, 3, 1]  # Days before expiry to send reminders
    GRACE_PERIOD_DAYS = 0  # No grace period - suspend immediately on expiry
    
    def __init__(
        self,
        *,
        db_session: AsyncSession,
        redis_client: Optional[redis.Redis] = None,
    ):
        self.db = db_session
        self.redis = redis_client
    
    async def scan_expiring_documents(self) -> Dict[str, Any]:
        """
        Scan all driver documents for upcoming expiries.
        
        CLO: Daily compliance check
        
        Returns:
            Summary of documents scanned and actions queued
        """
        print("📅 Document Expiry Monitor: Scanning for expiring documents...")
        
        # Get all verified documents with expiry dates
        stmt = select(DriverDocument).where(
            and_(
                DriverDocument.verification_status == "VERIFIED",
                DriverDocument.expiry_date.isnot(None),
            )
        )
        
        result = await self.db.execute(stmt)
        documents = result.scalars().all()
        
        today = datetime.utcnow().date()
        
        actions_queued = 0
        expired_count = 0
        expiring_soon_count = 0
        
        for doc in documents:
            try:
                expiry_date = datetime.strptime(doc.expiry_date, "%Y-%m-%d").date()
                days_until_expiry = (expiry_date - today).days
                
                if days_until_expiry < 0:
                    # Document expired
                    expired_count += 1
                    await self._handle_expired_document(doc, days_until_expiry)
                    actions_queued += 1
                
                elif days_until_expiry <= 30:
                    # Document expiring soon
                    expiring_soon_count += 1
                    await self._queue_expiry_action(doc, days_until_expiry)
                    actions_queued += 1
            
            except ValueError:
                # Invalid date format - log for CDO
                print(f"⚠️ Invalid expiry date format for doc {doc.id}: {doc.expiry_date}")
                continue
        
        return {
            "total_scanned": len(documents),
            "expired": expired_count,
            "expiring_soon": expiring_soon_count,
            "actions_queued": actions_queued,
        }
    
    async def process_expiry_queue(self) -> Dict[str, Any]:
        """
        Process queued expiry actions (reminders and suspensions).
        
        CHRO: Execute driver lifecycle actions
        
        Returns:
            Summary of actions processed
        """
        print("⚙️ Document Expiry Monitor: Processing expiry queue...")
        
        # Get unprocessed queue items
        stmt = select(DocumentExpiryQueue).where(
            DocumentExpiryQueue.processed == False
        ).order_by(DocumentExpiryQueue.days_until_expiry)
        
        result = await self.db.execute(stmt)
        queue_items = result.scalars().all()
        
        reminders_sent = 0
        suspensions_triggered = 0
        
        for item in queue_items:
            if item.days_until_expiry < 0 and not item.suspension_triggered:
                # Trigger suspension
                await self._suspend_driver(item)
                suspensions_triggered += 1
            
            elif item.days_until_expiry in self.REMINDER_DAYS and not item.reminder_sent:
                # Send reminder
                await self._send_expiry_reminder(item)
                reminders_sent += 1
            
            # Mark as processed
            item.processed = True
        
        await self.db.commit()
        
        return {
            "queue_items_processed": len(queue_items),
            "reminders_sent": reminders_sent,
            "suspensions_triggered": suspensions_triggered,
        }
    
    async def _handle_expired_document(
        self,
        doc: DriverDocument,
        days_until_expiry: int,
    ) -> None:
        """
        Handle expired document - immediate suspension.
        
        CLO: Zero tolerance for expired documents
        """
        print(f"🚨 EXPIRED: {doc.document_type} for driver {doc.driver_id} (expired {abs(days_until_expiry)} days ago)")
        
        # Update document status
        doc.verification_status = "EXPIRED"
        
        # Queue suspension
        await self._queue_expiry_action(doc, days_until_expiry)
        
        # Audit log
        await self._log_audit_event(
            driver_id=doc.driver_id,
            document_id=doc.id,
            event_type="DOCUMENT_EXPIRED",
            old_status="VERIFIED",
            new_status="EXPIRED",
            metadata={
                "document_type": doc.document_type,
                "expiry_date": doc.expiry_date,
                "days_overdue": abs(days_until_expiry),
            },
        )
        
        await self.db.commit()
    
    async def _queue_expiry_action(
        self,
        doc: DriverDocument,
        days_until_expiry: int,
    ) -> None:
        """
        Queue expiry action (reminder or suspension).
        
        CDO: Data-driven action scheduling
        """
        # Check if already queued
        stmt = select(DocumentExpiryQueue).where(
            and_(
                DocumentExpiryQueue.document_id == doc.id,
                DocumentExpiryQueue.processed == False,
            )
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            # Update days until expiry
            existing.days_until_expiry = days_until_expiry
        else:
            # Create new queue item
            queue_item = DocumentExpiryQueue(
                driver_id=doc.driver_id,
                document_id=doc.id,
                document_type=doc.document_type,
                expiry_date=doc.expiry_date,
                days_until_expiry=days_until_expiry,
            )
            self.db.add(queue_item)
        
        await self.db.commit()
    
    async def _suspend_driver(self, queue_item: DocumentExpiryQueue) -> None:
        """
        Suspend driver due to expired document.
        
        CLO: Legal compliance enforcement
        CHRO: Driver suspension workflow
        """
        print(f"🔒 SUSPENDING driver {queue_item.driver_id} - {queue_item.document_type} expired")
        
        # Get or create verification status
        stmt = select(DriverVerificationStatus).where(
            DriverVerificationStatus.driver_id == queue_item.driver_id
        )
        result = await self.db.execute(stmt)
        status = result.scalar_one_or_none()
        
        if not status:
            status = DriverVerificationStatus(driver_id=queue_item.driver_id)
            self.db.add(status)
        
        # Suspend driver
        status.is_suspended = True
        status.suspension_reason = f"{queue_item.document_type} expired on {queue_item.expiry_date}"
        status.suspended_at = datetime.utcnow()
        status.can_accept_rides = False
        status.overall_status = "SUSPENDED"
        
        # Update queue item
        queue_item.suspension_triggered = True
        queue_item.suspension_triggered_at = datetime.utcnow()
        
        # Write to Redis for real-time enforcement
        if self.redis:
            await self.redis.set(
                f"sentinel:frozen:{queue_item.driver_id}",
                f"DOCUMENT_EXPIRED:{queue_item.document_type}",
                ex=86400 * 365,  # 1 year TTL
            )
        
        # Audit log
        await self._log_audit_event(
            driver_id=queue_item.driver_id,
            document_id=queue_item.document_id,
            event_type="DRIVER_SUSPENDED",
            old_status="ACTIVE",
            new_status="SUSPENDED",
            metadata={
                "reason": status.suspension_reason,
                "document_type": queue_item.document_type,
                "expiry_date": queue_item.expiry_date,
            },
        )
        
        await self.db.commit()
        
        print(f"✅ Driver {queue_item.driver_id} suspended successfully")
    
    async def _send_expiry_reminder(self, queue_item: DocumentExpiryQueue) -> None:
        """
        Send expiry reminder to driver.
        
        CHRO: Proactive driver communication
        """
        print(f"📧 Sending reminder to driver {queue_item.driver_id} - {queue_item.document_type} expires in {queue_item.days_until_expiry} days")
        
        # In production, integrate with communications-service
        # For now, write to Redis queue for pickup
        if self.redis:
            reminder_payload = {
                "driver_id": queue_item.driver_id,
                "document_type": queue_item.document_type,
                "expiry_date": queue_item.expiry_date,
                "days_until_expiry": queue_item.days_until_expiry,
                "message": f"Your {queue_item.document_type} expires in {queue_item.days_until_expiry} days. Please renew to avoid suspension.",
            }
            
            await self.redis.lpush(
                "notifications:driver:document_expiry",
                str(reminder_payload),
            )
        
        # Update queue item
        queue_item.reminder_sent = True
        queue_item.reminder_sent_at = datetime.utcnow()
        
        # Audit log
        await self._log_audit_event(
            driver_id=queue_item.driver_id,
            document_id=queue_item.document_id,
            event_type="EXPIRY_REMINDER_SENT",
            old_status=None,
            new_status=None,
            metadata={
                "document_type": queue_item.document_type,
                "days_until_expiry": queue_item.days_until_expiry,
            },
        )
        
        await self.db.commit()
    
    async def _log_audit_event(
        self,
        *,
        driver_id: str,
        document_id: Any,
        event_type: str,
        old_status: Optional[str],
        new_status: Optional[str],
        metadata: Dict[str, Any],
    ) -> None:
        """
        Log audit event.
        
        CDO: Comprehensive audit trail
        """
        audit = DriverVerificationAudit(
            driver_id=driver_id,
            document_id=document_id,
            event_type=event_type,
            old_status=old_status,
            new_status=new_status,
            metadata=metadata,
            performed_by="SYSTEM:DocumentExpiryMonitor",
        )
        self.db.add(audit)
    
    async def check_driver_eligibility(self, driver_id: str) -> Dict[str, Any]:
        """
        Check if driver is eligible to accept rides.
        
        CLO: Real-time compliance check
        
        Returns:
            Eligibility status with reasons
        """
        stmt = select(DriverVerificationStatus).where(
            DriverVerificationStatus.driver_id == driver_id
        )
        result = await self.db.execute(stmt)
        status = result.scalar_one_or_none()
        
        if not status:
            return {
                "eligible": False,
                "reason": "VERIFICATION_INCOMPLETE",
                "message": "Driver verification not started",
            }
        
        if status.is_suspended:
            return {
                "eligible": False,
                "reason": "SUSPENDED",
                "message": status.suspension_reason,
                "suspended_at": status.suspended_at.isoformat() if status.suspended_at else None,
            }
        
        if not status.can_accept_rides:
            return {
                "eligible": False,
                "reason": "VERIFICATION_INCOMPLETE",
                "message": f"Overall status: {status.overall_status}",
            }
        
        return {
            "eligible": True,
            "reason": "VERIFIED",
            "message": "Driver is eligible to accept rides",
            "next_expiry_date": status.next_expiry_date,
            "next_expiry_document": status.next_expiry_document,
        }
    
    async def reactivate_driver(
        self,
        driver_id: str,
        *,
        reactivated_by: str,
    ) -> Dict[str, Any]:
        """
        Reactivate suspended driver after document renewal.
        
        CHRO: Driver reactivation workflow
        CLO: Verify compliance before reactivation
        
        Returns:
            Reactivation result
        """
        print(f"🔓 Attempting to reactivate driver {driver_id}...")
        
        # Get verification status
        stmt = select(DriverVerificationStatus).where(
            DriverVerificationStatus.driver_id == driver_id
        )
        result = await self.db.execute(stmt)
        status = result.scalar_one_or_none()
        
        if not status:
            return {
                "success": False,
                "reason": "Driver verification status not found",
            }
        
        if not status.is_suspended:
            return {
                "success": False,
                "reason": "Driver is not suspended",
            }
        
        # Check if all documents are valid
        stmt = select(DriverDocument).where(
            and_(
                DriverDocument.driver_id == driver_id,
                DriverDocument.document_type.in_(["DRIVING_LICENSE", "VEHICLE_RC"]),
            )
        )
        result = await self.db.execute(stmt)
        documents = result.scalars().all()
        
        today = datetime.utcnow().date()
        
        for doc in documents:
            if doc.verification_status != "VERIFIED":
                return {
                    "success": False,
                    "reason": f"{doc.document_type} not verified",
                }
            
            if doc.expiry_date:
                try:
                    expiry_date = datetime.strptime(doc.expiry_date, "%Y-%m-%d").date()
                    if expiry_date <= today:
                        return {
                            "success": False,
                            "reason": f"{doc.document_type} expired on {doc.expiry_date}",
                        }
                except ValueError:
                    return {
                        "success": False,
                        "reason": f"Invalid expiry date for {doc.document_type}",
                    }
        
        # All checks passed - reactivate
        old_status = status.overall_status
        status.is_suspended = False
        status.suspension_reason = None
        status.suspended_at = None
        status.can_accept_rides = True
        status.overall_status = "VERIFIED"
        
        # Remove from Redis frozen list
        if self.redis:
            await self.redis.delete(f"sentinel:frozen:{driver_id}")
        
        # Audit log
        await self._log_audit_event(
            driver_id=driver_id,
            document_id=documents[0].id if documents else None,
            event_type="DRIVER_REACTIVATED",
            old_status=old_status,
            new_status="VERIFIED",
            metadata={
                "reactivated_by": reactivated_by,
                "previous_suspension_reason": status.suspension_reason,
            },
        )
        
        await self.db.commit()
        
        print(f"✅ Driver {driver_id} reactivated successfully")
        
        return {
            "success": True,
            "message": "Driver reactivated successfully",
        }

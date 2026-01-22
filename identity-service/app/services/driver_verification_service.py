"""
Driver Verification Service

CHRO: Driver onboarding orchestration
CLO: Compliance validation
CSO: Security and document authenticity
CDO: Data quality and audit logging
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

import redis.asyncio as redis
from cryptography.fernet import Fernet
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.digilocker_adapter import (
    DigiLockerAdapter,
    DigiLockerDocument,
    DocumentType,
    VerificationStatus,
)
from app.models.driver_verification import (
    DriverDocument,
    DriverVerificationStatus,
    DriverVerificationAudit,
    DigiLockerAPIAudit,
)


class DriverVerificationService:
    """
    Orchestrates driver verification workflow.
    
    Workflow:
    1. Driver initiates verification
    2. Fetch documents from DigiLocker (with retries)
    3. Validate document authenticity
    4. Encrypt and store document data
    5. Update verification status
    6. Enable ride acceptance if all docs valid
    """
    
    def __init__(
        self,
        *,
        db_session: AsyncSession,
        redis_client: Optional[redis.Redis] = None,
        encryption_key: str,
        digilocker_api_key: str,
    ):
        self.db = db_session
        self.redis = redis_client
        self.encryption_key = encryption_key
        self.digilocker_api_key = digilocker_api_key
        
        # Initialize Fernet for PII encryption
        self.cipher = Fernet(encryption_key.encode('utf-8'))
    
    async def verify_driving_license(
        self,
        *,
        driver_id: str,
        dl_number: str,
        dob: str,
        initiated_by: str,
    ) -> Dict[str, Any]:
        """
        Verify driving license via DigiLocker.
        
        CHRO: Driver onboarding step
        CLO: Legal document validation
        CSO: Secure document retrieval
        
        Args:
            driver_id: Unique driver identifier
            dl_number: Driving license number
            dob: Date of birth (YYYY-MM-DD)
            initiated_by: Who initiated verification (driver_id or admin_id)
        
        Returns:
            Verification result with status
        """
        print(f"🔍 Verifying DL for driver {driver_id}...")
        
        # Check if already verified
        existing = await self._get_document(driver_id, DocumentType.DRIVING_LICENSE)
        if existing and existing.verification_status == "VERIFIED":
            return {
                "success": True,
                "status": "ALREADY_VERIFIED",
                "message": "Driving license already verified",
                "verified_at": existing.verified_at.isoformat() if existing.verified_at else None,
            }
        
        # Fetch from DigiLocker with resilience
        start_time = datetime.utcnow()
        
        try:
            async with DigiLockerAdapter(
                api_key=self.digilocker_api_key,
                timeout=30.0,
                max_retries=3,
            ) as digilocker:
                dl_doc = await digilocker.fetch_driving_license(
                    dl_number=dl_number,
                    dob=dob,
                )
                
                # Log DigiLocker API call
                await self._log_digilocker_call(
                    driver_id=driver_id,
                    document_type=DocumentType.DRIVING_LICENSE,
                    document_number=dl_number,
                    status_code=200,
                    response_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                )
        
        except Exception as e:
            # Log failure
            await self._log_digilocker_call(
                driver_id=driver_id,
                document_type=DocumentType.DRIVING_LICENSE,
                document_number=dl_number,
                status_code=500,
                response_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                error_message=str(e),
            )
            
            # Update document status to FAILED
            if existing:
                existing.verification_status = "FAILED"
                existing.failure_reason = str(e)
                await self.db.commit()
            
            return {
                "success": False,
                "status": "VERIFICATION_FAILED",
                "message": f"DigiLocker error: {str(e)}",
            }
        
        # Encrypt raw data (CSO: PII protection)
        encrypted_data = self._encrypt_document_data(dl_doc.raw_data)
        
        # Store or update document
        if existing:
            # Update existing
            existing.document_number = dl_doc.document_number
            existing.verification_status = "VERIFIED"
            existing.holder_name = dl_doc.name
            existing.dob = dl_doc.dob
            existing.issue_date = dl_doc.issue_date
            existing.expiry_date = dl_doc.expiry_date
            existing.issuing_authority = dl_doc.issuing_authority
            existing.checksum = dl_doc.checksum
            existing.raw_data_encrypted = encrypted_data
            existing.verified_at = datetime.utcnow()
            existing.verified_by = initiated_by
            existing.verification_method = "DIGILOCKER"
            existing.failure_reason = None
            
            doc = existing
        else:
            # Create new
            doc = DriverDocument(
                driver_id=driver_id,
                document_type=DocumentType.DRIVING_LICENSE.value,
                document_number=dl_doc.document_number,
                verification_status="VERIFIED",
                holder_name=dl_doc.name,
                dob=dl_doc.dob,
                issue_date=dl_doc.issue_date,
                expiry_date=dl_doc.expiry_date,
                issuing_authority=dl_doc.issuing_authority,
                checksum=dl_doc.checksum,
                raw_data_encrypted=encrypted_data,
                verified_at=datetime.utcnow(),
                verified_by=initiated_by,
                verification_method="DIGILOCKER",
                created_by=initiated_by,
            )
            self.db.add(doc)
        
        # Audit log
        await self._log_audit_event(
            driver_id=driver_id,
            document_id=doc.id,
            event_type="DL_VERIFIED",
            old_status=existing.verification_status if existing else None,
            new_status="VERIFIED",
            metadata={
                "dl_number": dl_number,
                "expiry_date": dl_doc.expiry_date,
                "issuing_authority": dl_doc.issuing_authority,
            },
            performed_by=initiated_by,
        )
        
        # Update overall verification status
        await self._update_verification_status(driver_id)
        
        await self.db.commit()
        
        print(f"✅ DL verified for driver {driver_id}")
        
        return {
            "success": True,
            "status": "VERIFIED",
            "message": "Driving license verified successfully",
            "document_id": str(doc.id),
            "expiry_date": dl_doc.expiry_date,
            "holder_name": dl_doc.name,
        }
    
    async def verify_vehicle_rc(
        self,
        *,
        driver_id: str,
        rc_number: str,
        owner_name: str,
        initiated_by: str,
    ) -> Dict[str, Any]:
        """
        Verify vehicle RC via DigiLocker.
        
        Similar flow to DL verification.
        """
        print(f"🔍 Verifying RC for driver {driver_id}...")
        
        existing = await self._get_document(driver_id, DocumentType.VEHICLE_RC)
        if existing and existing.verification_status == "VERIFIED":
            return {
                "success": True,
                "status": "ALREADY_VERIFIED",
                "message": "Vehicle RC already verified",
                "verified_at": existing.verified_at.isoformat() if existing.verified_at else None,
            }
        
        start_time = datetime.utcnow()
        
        try:
            async with DigiLockerAdapter(
                api_key=self.digilocker_api_key,
                timeout=30.0,
                max_retries=3,
            ) as digilocker:
                rc_doc = await digilocker.fetch_vehicle_rc(
                    rc_number=rc_number,
                    owner_name=owner_name,
                )
                
                await self._log_digilocker_call(
                    driver_id=driver_id,
                    document_type=DocumentType.VEHICLE_RC,
                    document_number=rc_number,
                    status_code=200,
                    response_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                )
        
        except Exception as e:
            await self._log_digilocker_call(
                driver_id=driver_id,
                document_type=DocumentType.VEHICLE_RC,
                document_number=rc_number,
                status_code=500,
                response_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                error_message=str(e),
            )
            
            if existing:
                existing.verification_status = "FAILED"
                existing.failure_reason = str(e)
                await self.db.commit()
            
            return {
                "success": False,
                "status": "VERIFICATION_FAILED",
                "message": f"DigiLocker error: {str(e)}",
            }
        
        encrypted_data = self._encrypt_document_data(rc_doc.raw_data)
        
        if existing:
            existing.document_number = rc_doc.document_number
            existing.verification_status = "VERIFIED"
            existing.holder_name = rc_doc.name
            existing.issue_date = rc_doc.issue_date
            existing.expiry_date = rc_doc.expiry_date
            existing.issuing_authority = rc_doc.issuing_authority
            existing.checksum = rc_doc.checksum
            existing.raw_data_encrypted = encrypted_data
            existing.verified_at = datetime.utcnow()
            existing.verified_by = initiated_by
            existing.verification_method = "DIGILOCKER"
            existing.failure_reason = None
            
            doc = existing
        else:
            doc = DriverDocument(
                driver_id=driver_id,
                document_type=DocumentType.VEHICLE_RC.value,
                document_number=rc_doc.document_number,
                verification_status="VERIFIED",
                holder_name=rc_doc.name,
                issue_date=rc_doc.issue_date,
                expiry_date=rc_doc.expiry_date,
                issuing_authority=rc_doc.issuing_authority,
                checksum=rc_doc.checksum,
                raw_data_encrypted=encrypted_data,
                verified_at=datetime.utcnow(),
                verified_by=initiated_by,
                verification_method="DIGILOCKER",
                created_by=initiated_by,
            )
            self.db.add(doc)
        
        await self._log_audit_event(
            driver_id=driver_id,
            document_id=doc.id,
            event_type="RC_VERIFIED",
            old_status=existing.verification_status if existing else None,
            new_status="VERIFIED",
            metadata={
                "rc_number": rc_number,
                "expiry_date": rc_doc.expiry_date,
                "issuing_authority": rc_doc.issuing_authority,
            },
            performed_by=initiated_by,
        )
        
        await self._update_verification_status(driver_id)
        await self.db.commit()
        
        print(f"✅ RC verified for driver {driver_id}")
        
        return {
            "success": True,
            "status": "VERIFIED",
            "message": "Vehicle RC verified successfully",
            "document_id": str(doc.id),
            "expiry_date": rc_doc.expiry_date,
            "holder_name": rc_doc.name,
        }
    
    async def get_verification_status(self, driver_id: str) -> Dict[str, Any]:
        """
        Get comprehensive verification status for driver.
        
        CHRO: Driver onboarding progress tracking
        """
        stmt = select(DriverVerificationStatus).where(
            DriverVerificationStatus.driver_id == driver_id
        )
        result = await self.db.execute(stmt)
        status = result.scalar_one_or_none()
        
        if not status:
            return {
                "driver_id": driver_id,
                "overall_status": "NOT_STARTED",
                "can_accept_rides": False,
                "documents": {},
            }
        
        # Get individual documents
        stmt = select(DriverDocument).where(
            DriverDocument.driver_id == driver_id
        )
        result = await self.db.execute(stmt)
        documents = result.scalars().all()
        
        docs_status = {}
        for doc in documents:
            docs_status[doc.document_type] = {
                "status": doc.verification_status,
                "verified_at": doc.verified_at.isoformat() if doc.verified_at else None,
                "expiry_date": doc.expiry_date,
                "failure_reason": doc.failure_reason,
            }
        
        return {
            "driver_id": driver_id,
            "overall_status": status.overall_status,
            "can_accept_rides": status.can_accept_rides,
            "is_suspended": status.is_suspended,
            "suspension_reason": status.suspension_reason,
            "documents": docs_status,
            "next_expiry_date": status.next_expiry_date,
            "next_expiry_document": status.next_expiry_document,
            "verification_completed_at": status.verification_completed_at.isoformat() if status.verification_completed_at else None,
        }
    
    async def _get_document(
        self,
        driver_id: str,
        doc_type: DocumentType,
    ) -> Optional[DriverDocument]:
        """Get existing document."""
        stmt = select(DriverDocument).where(
            and_(
                DriverDocument.driver_id == driver_id,
                DriverDocument.document_type == doc_type.value,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _update_verification_status(self, driver_id: str) -> None:
        """
        Update overall verification status.
        
        CHRO: Determine if driver can accept rides
        CLO: Ensure all required documents verified
        """
        # Get or create status
        stmt = select(DriverVerificationStatus).where(
            DriverVerificationStatus.driver_id == driver_id
        )
        result = await self.db.execute(stmt)
        status = result.scalar_one_or_none()
        
        if not status:
            status = DriverVerificationStatus(driver_id=driver_id)
            self.db.add(status)
        
        # Get all documents
        stmt = select(DriverDocument).where(
            DriverDocument.driver_id == driver_id
        )
        result = await self.db.execute(stmt)
        documents = result.scalars().all()
        
        # Update individual document flags
        for doc in documents:
            if doc.document_type == DocumentType.DRIVING_LICENSE.value:
                status.dl_verified = (doc.verification_status == "VERIFIED")
            elif doc.document_type == DocumentType.VEHICLE_RC.value:
                status.rc_verified = (doc.verification_status == "VERIFIED")
            elif doc.document_type == DocumentType.AADHAAR.value:
                status.aadhaar_verified = (doc.verification_status == "VERIFIED")
        
        # Determine overall status
        if status.dl_verified and status.rc_verified:
            status.overall_status = "VERIFIED"
            status.can_accept_rides = True
            status.verification_completed_at = datetime.utcnow()
        elif status.dl_verified or status.rc_verified:
            status.overall_status = "PARTIAL"
            status.can_accept_rides = False
        else:
            status.overall_status = "INCOMPLETE"
            status.can_accept_rides = False
        
        # Calculate next expiry
        expiry_dates = []
        for doc in documents:
            if doc.expiry_date and doc.verification_status == "VERIFIED":
                try:
                    expiry_dt = datetime.strptime(doc.expiry_date, "%Y-%m-%d")
                    expiry_dates.append((expiry_dt, doc.document_type))
                except ValueError:
                    pass
        
        if expiry_dates:
            expiry_dates.sort()
            next_expiry_dt, next_expiry_type = expiry_dates[0]
            status.next_expiry_date = next_expiry_dt.strftime("%Y-%m-%d")
            status.next_expiry_document = next_expiry_type
        
        status.last_checked_at = datetime.utcnow()
    
    def _encrypt_document_data(self, data: Dict[str, Any]) -> str:
        """
        Encrypt document data for storage.
        
        CSO: PII protection at rest
        """
        json_data = json.dumps(data, ensure_ascii=False)
        encrypted = self.cipher.encrypt(json_data.encode('utf-8'))
        return encrypted.decode('utf-8')
    
    def _decrypt_document_data(self, encrypted_data: str) -> Dict[str, Any]:
        """Decrypt document data."""
        decrypted = self.cipher.decrypt(encrypted_data.encode('utf-8'))
        return json.loads(decrypted.decode('utf-8'))
    
    async def _log_audit_event(
        self,
        *,
        driver_id: str,
        document_id: UUID,
        event_type: str,
        old_status: Optional[str],
        new_status: Optional[str],
        metadata: Dict[str, Any],
        performed_by: str,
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
            performed_by=performed_by,
        )
        self.db.add(audit)
    
    async def _log_digilocker_call(
        self,
        *,
        driver_id: str,
        document_type: DocumentType,
        document_number: str,
        status_code: int,
        response_time_ms: int,
        error_message: Optional[str] = None,
    ) -> None:
        """
        Log DigiLocker API call.
        
        CDO: API monitoring and rate limit tracking
        """
        audit = DigiLockerAPIAudit(
            driver_id=driver_id,
            document_type=document_type.value,
            document_number=document_number,
            status_code=status_code,
            response_time_ms=response_time_ms,
            error_message=error_message,
            rate_limited=(status_code == 429),
        )
        self.db.add(audit)

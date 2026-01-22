"""
Vehicle Ownership Verification Service

Handles verification for both owned and rented vehicles with proper legal documentation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession


class VehicleOwnershipType(str, Enum):
    OWNED = "owned"
    RENTED = "rented"
    LEASED = "leased"
    COMPANY_PROVIDED = "company_provided"


class RentalDocumentType(str, Enum):
    RENTAL_AGREEMENT = "rental_agreement"
    POWER_OF_ATTORNEY = "power_of_attorney"
    OWNER_CONSENT_LETTER = "owner_consent_letter"
    LEASE_AGREEMENT = "lease_agreement"
    NOTARIZED_AUTHORIZATION = "notarized_authorization"


class DocumentVerificationStatus(str, Enum):
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    VERIFIED = "verified"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class RentalDocumentRequirements:
    """Required documents for rented vehicle verification."""
    ownership_type: VehicleOwnershipType
    required_documents: List[RentalDocumentType]
    additional_requirements: List[str]
    verification_level: str  # BASIC, STANDARD, ENHANCED


# Document requirements by ownership type
RENTAL_REQUIREMENTS = {
    VehicleOwnershipType.OWNED: RentalDocumentRequirements(
        ownership_type=VehicleOwnershipType.OWNED,
        required_documents=[],
        additional_requirements=[
            "Vehicle RC in driver's name",
            "Valid insurance in driver's name",
        ],
        verification_level="BASIC",
    ),
    
    VehicleOwnershipType.RENTED: RentalDocumentRequirements(
        ownership_type=VehicleOwnershipType.RENTED,
        required_documents=[
            RentalDocumentType.RENTAL_AGREEMENT,
            RentalDocumentType.OWNER_CONSENT_LETTER,
            RentalDocumentType.NOTARIZED_AUTHORIZATION,
        ],
        additional_requirements=[
            "Vehicle RC (owner's name)",
            "Owner's driving license copy",
            "Owner's Aadhaar copy",
            "Rental agreement (minimum 6 months validity)",
            "Owner consent letter (lawyer attested)",
            "Notarized authorization for commercial use",
            "Valid insurance with driver as named driver",
        ],
        verification_level="ENHANCED",
    ),
    
    VehicleOwnershipType.LEASED: RentalDocumentRequirements(
        ownership_type=VehicleOwnershipType.LEASED,
        required_documents=[
            RentalDocumentType.LEASE_AGREEMENT,
            RentalDocumentType.POWER_OF_ATTORNEY,
        ],
        additional_requirements=[
            "Vehicle RC (leasing company name)",
            "Lease agreement (minimum 12 months validity)",
            "Power of Attorney from leasing company",
            "Valid insurance with driver as named driver",
            "Leasing company authorization letter",
        ],
        verification_level="STANDARD",
    ),
    
    VehicleOwnershipType.COMPANY_PROVIDED: RentalDocumentRequirements(
        ownership_type=VehicleOwnershipType.COMPANY_PROVIDED,
        required_documents=[
            RentalDocumentType.OWNER_CONSENT_LETTER,
        ],
        additional_requirements=[
            "Vehicle RC (company name)",
            "Company authorization letter (on letterhead)",
            "Valid insurance with driver as named driver",
            "Employment proof or contract",
        ],
        verification_level="STANDARD",
    ),
}


class VehicleOwnershipVerificationService:
    """
    Verifies vehicle ownership and rental documentation.
    
    Workflow:
    1. Driver declares ownership type (owned/rented/leased)
    2. System shows required documents
    3. Driver uploads documents
    4. Manual verification by admin team
    5. Lawyer attestation verification
    6. Approval or rejection
    """
    
    def __init__(self, db_session: AsyncSession, redis_client=None):
        self.db = db_session
        self.redis = redis_client
    
    async def get_required_documents(
        self,
        ownership_type: VehicleOwnershipType,
    ) -> Dict[str, any]:
        """
        Get required documents for vehicle ownership type.
        
        Args:
            ownership_type: Type of vehicle ownership
            
        Returns:
            Required documents and verification level
        """
        requirements = RENTAL_REQUIREMENTS[ownership_type]
        
        return {
            "ownership_type": ownership_type.value,
            "required_documents": [doc.value for doc in requirements.required_documents],
            "additional_requirements": requirements.additional_requirements,
            "verification_level": requirements.verification_level,
            "estimated_verification_time": self._get_verification_time(requirements.verification_level),
        }
    
    async def submit_rental_documents(
        self,
        driver_id: str,
        vehicle_rc_number: str,
        ownership_type: VehicleOwnershipType,
        documents: Dict[str, str],  # document_type -> file_path/url
        owner_details: Dict[str, str],
        rental_details: Dict[str, any],
    ) -> Dict[str, any]:
        """
        Submit rental vehicle documents for verification.
        
        Args:
            driver_id: Driver identifier
            vehicle_rc_number: Vehicle registration number
            ownership_type: Type of ownership
            documents: Uploaded document paths
            owner_details: Vehicle owner information
            rental_details: Rental agreement details
            
        Returns:
            Submission result with verification status
        """
        # Validate required documents are provided
        requirements = RENTAL_REQUIREMENTS[ownership_type]
        missing_docs = []
        
        for required_doc in requirements.required_documents:
            if required_doc.value not in documents:
                missing_docs.append(required_doc.value)
        
        if missing_docs:
            return {
                "success": False,
                "error": "Missing required documents",
                "missing_documents": missing_docs,
            }
        
        # Validate rental agreement validity
        if ownership_type == VehicleOwnershipType.RENTED:
            rental_validity_months = rental_details.get("validity_months", 0)
            if rental_validity_months < 6:
                return {
                    "success": False,
                    "error": "Rental agreement must have minimum 6 months validity",
                }
        
        # Create verification record
        # In production: Store in database
        verification_id = f"rental_verify_{driver_id}_{int(datetime.utcnow().timestamp())}"
        
        # Store in Redis for manual review queue
        if self.redis:
            verification_data = {
                "verification_id": verification_id,
                "driver_id": driver_id,
                "vehicle_rc": vehicle_rc_number,
                "ownership_type": ownership_type.value,
                "documents": documents,
                "owner_details": owner_details,
                "rental_details": rental_details,
                "status": DocumentVerificationStatus.PENDING.value,
                "submitted_at": datetime.utcnow().isoformat(),
            }
            
            # Add to manual review queue
            await self.redis.lpush("rental_verification_queue", str(verification_data))
        
        return {
            "success": True,
            "verification_id": verification_id,
            "status": DocumentVerificationStatus.PENDING.value,
            "message": "Documents submitted for manual verification",
            "estimated_verification_time": self._get_verification_time(requirements.verification_level),
            "next_steps": [
                "Our team will review your documents within 24-48 hours",
                "Lawyer attestation will be verified",
                "Owner consent will be confirmed",
                "You will be notified via SMS and email",
            ],
        }
    
    async def verify_lawyer_attestation(
        self,
        document_id: str,
        lawyer_details: Dict[str, str],
    ) -> Dict[str, any]:
        """
        Verify lawyer attestation on rental documents.
        
        Args:
            document_id: Document identifier
            lawyer_details: Lawyer information (name, bar council number, contact)
            
        Returns:
            Verification result
        """
        # In production:
        # 1. Verify lawyer's bar council registration
        # 2. Contact lawyer to confirm attestation
        # 3. Check attestation stamp and signature
        # 4. Verify document authenticity
        
        # For now, return structure
        return {
            "document_id": document_id,
            "lawyer_verified": False,
            "bar_council_verified": False,
            "attestation_valid": False,
            "verification_notes": "Manual verification required",
        }
    
    async def verify_owner_consent(
        self,
        driver_id: str,
        owner_details: Dict[str, str],
        consent_letter_path: str,
    ) -> Dict[str, any]:
        """
        Verify vehicle owner's consent for commercial use.
        
        Args:
            driver_id: Driver identifier
            owner_details: Owner information
            consent_letter_path: Path to consent letter
            
        Returns:
            Verification result
        """
        # In production:
        # 1. Verify owner's identity (Aadhaar, DL)
        # 2. Contact owner to confirm consent
        # 3. Verify signature on consent letter
        # 4. Check consent validity period
        
        # For now, return structure
        return {
            "driver_id": driver_id,
            "owner_verified": False,
            "consent_valid": False,
            "consent_expiry": None,
            "verification_notes": "Owner contact verification pending",
        }
    
    def _get_verification_time(self, verification_level: str) -> str:
        """Get estimated verification time based on level."""
        times = {
            "BASIC": "2-4 hours",
            "STANDARD": "24-48 hours",
            "ENHANCED": "48-72 hours",
        }
        return times.get(verification_level, "24-48 hours")

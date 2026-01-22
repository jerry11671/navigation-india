"""
Registration Domain Entities - Passenger and Driver registration.

Pure business objects with no infrastructure dependencies.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


@dataclass
class EmergencyContact:
    """Emergency contact information."""
    name: str
    phone_number: str
    relationship: Optional[str] = None  # e.g., "Spouse", "Parent", "Friend"
    is_primary: bool = False  # Primary contact for SOS


class DriverStatus(str, Enum):
    """Driver registration status."""
    INCOMPLETE = "INCOMPLETE"
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REJECTED = "REJECTED"


class PassengerStatus(str, Enum):
    """Passenger registration status."""
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    KYC_PENDING = "KYC_PENDING"
    KYC_COMPLETE = "KYC_COMPLETE"
    SUSPENDED = "SUSPENDED"


class DocumentType(str, Enum):
    """Document types for Indian compliance."""
    # Identity
    PAN_CARD = "PAN_CARD"
    AADHAAR = "AADHAAR"
    EPIC_CARD = "EPIC_CARD"  # Fallback for Aadhaar
    FAMILY_REFERENCE_1 = "FAMILY_REFERENCE_1"
    FAMILY_REFERENCE_2 = "FAMILY_REFERENCE_2"
    
    # License
    COMMERCIAL_DRIVING_LICENSE = "COMMERCIAL_DRIVING_LICENSE"
    
    # Vehicle
    REGISTRATION_CERTIFICATE = "REGISTRATION_CERTIFICATE"
    FITNESS_CERTIFICATE = "FITNESS_CERTIFICATE"
    PUC = "PUC"  # Pollution Under Control
    
    # Condition
    VEHICLE_PHOTO_FRONT = "VEHICLE_PHOTO_FRONT"
    VEHICLE_PHOTO_BACK = "VEHICLE_PHOTO_BACK"
    VEHICLE_PHOTO_LEFT = "VEHICLE_PHOTO_LEFT"
    VEHICLE_PHOTO_RIGHT = "VEHICLE_PHOTO_RIGHT"
    
    # Safety
    PANIC_BUTTON_VERIFICATION = "PANIC_BUTTON_VERIFICATION"
    
    # Compliance
    POLICE_VERIFICATION = "POLICE_VERIFICATION"
    HEALTH_INSURANCE = "HEALTH_INSURANCE"
    TERM_INSURANCE = "TERM_INSURANCE"


@dataclass
class Document:
    """Document entity with metadata."""
    document_type: DocumentType
    document_id: str  # PAN number, Aadhaar number, etc.
    file_path: str  # Path to stored file
    expiry_date: Optional[str] = None  # ISO format
    issue_date: Optional[str] = None
    verified: bool = False
    verified_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "document_type": self.document_type.value,
            "document_id": self.document_id,
            "file_path": self.file_path,
            "expiry_date": self.expiry_date,
            "issue_date": self.issue_date,
            "verified": self.verified,
            "verified_at": self.verified_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Document":
        """Create from dictionary."""
        return cls(
            document_type=DocumentType(data["document_type"]),
            document_id=data["document_id"],
            file_path=data["file_path"],
            expiry_date=data.get("expiry_date"),
            issue_date=data.get("issue_date"),
            verified=data.get("verified", False),
            verified_at=data.get("verified_at"),
            metadata=data.get("metadata", {})
        )


@dataclass
class EmergencyContact:
    """Emergency contact information."""
    name: str
    phone_number: str
    relationship: Optional[str] = None  # e.g., "Spouse", "Parent", "Friend"
    is_primary: bool = False  # Primary contact for SOS


@dataclass
class Passenger:
    """
    Passenger/rider entity with High-Integrity IDV support.
    
    For Premium tiers, Name and Gender are locked to match extracted ID data.
    
    Safety Requirement: MUST have 2 emergency contacts configured to book a ride.
    """
    passenger_id: str
    phone_number: str
    email: Optional[str] = None
    name: Optional[str] = None
    gender: Optional[str] = None  # Locked from IDV for Premium tiers
    status: PassengerStatus = PassengerStatus.UNVERIFIED
    phone_verified: bool = False
    otp_verified_at: Optional[str] = None
    kyc_complete: bool = False
    idv_verified: bool = False  # High-integrity IDV completed
    idv_result: Optional[Dict[str, Any]] = None  # Extracted IDV data (locked fields)
    documents: List[Document] = field(default_factory=list)
    emergency_contacts: List[EmergencyContact] = field(default_factory=list)  # Minimum 2 required for booking
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def has_required_emergency_contacts(self) -> bool:
        """Check if passenger has minimum 2 emergency contacts."""
        return len(self.emergency_contacts) >= 2
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "passenger_id": self.passenger_id,
            "phone_number": self.phone_number,
            "email": self.email,
            "name": self.name,
            "gender": self.gender,
            "status": self.status.value,
            "phone_verified": self.phone_verified,
            "otp_verified_at": self.otp_verified_at,
            "kyc_complete": self.kyc_complete,
            "idv_verified": self.idv_verified,
            "idv_result": self.idv_result,
            "documents": [doc.to_dict() for doc in self.documents],
            "emergency_contacts": [
                {
                    "name": contact.name,
                    "phone_number": contact.phone_number,
                    "relationship": contact.relationship,
                    "is_primary": contact.is_primary
                }
                for contact in self.emergency_contacts
            ],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Passenger":
        """Create from dictionary."""
        emergency_contacts = []
        for contact_data in data.get("emergency_contacts", []):
            emergency_contacts.append(EmergencyContact(
                name=contact_data["name"],
                phone_number=contact_data["phone_number"],
                relationship=contact_data.get("relationship"),
                is_primary=contact_data.get("is_primary", False)
            ))
        
        return cls(
            passenger_id=data["passenger_id"],
            phone_number=data["phone_number"],
            email=data.get("email"),
            name=data.get("name"),
            gender=data.get("gender"),
            status=PassengerStatus(data.get("status", "UNVERIFIED")),
            phone_verified=data.get("phone_verified", False),
            otp_verified_at=data.get("otp_verified_at"),
            kyc_complete=data.get("kyc_complete", False),
            idv_verified=data.get("idv_verified", False),
            idv_result=data.get("idv_result"),
            documents=[Document.from_dict(doc) for doc in data.get("documents", [])],
            emergency_contacts=emergency_contacts,
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            updated_at=data.get("updated_at", datetime.utcnow().isoformat()),
            metadata=data.get("metadata", {})
        )


@dataclass
class Driver:
    """Driver entity with multi-stage onboarding."""
    driver_id: str
    phone_number: str
    email: Optional[str] = None
    name: Optional[str] = None
    status: DriverStatus = DriverStatus.INCOMPLETE
    phone_verified: bool = False
    
    # Identity documents
    pan_card: Optional[Document] = None
    aadhaar: Optional[Document] = None
    epic_card: Optional[Document] = None  # Fallback
    family_reference_1: Optional[Document] = None
    family_reference_2: Optional[Document] = None
    
    # License
    commercial_license: Optional[Document] = None
    license_experience_years: Optional[int] = None
    
    # Vehicle
    registration_certificate: Optional[Document] = None
    fitness_certificate: Optional[Document] = None
    puc: Optional[Document] = None
    vehicle_plate_type: Optional[str] = None  # Should be "COMMERCIAL_YELLOW"
    
    # Vehicle condition photos
    vehicle_photo_front: Optional[Document] = None
    vehicle_photo_back: Optional[Document] = None
    vehicle_photo_left: Optional[Document] = None
    vehicle_photo_right: Optional[Document] = None
    
    # Safety
    panic_button_verified: bool = False
    panic_button_verification: Optional[Document] = None
    
    # Compliance documents
    police_verification: Optional[Document] = None
    health_insurance: Optional[Document] = None
    term_insurance: Optional[Document] = None
    
    # Work capacity tracking
    daily_hours_worked: Dict[str, float] = field(default_factory=dict)  # date -> hours
    
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_all_documents(self) -> List[Document]:
        """Get all documents as a list."""
        docs = []
        for doc in [
            self.pan_card, self.aadhaar, self.epic_card,
            self.family_reference_1, self.family_reference_2,
            self.commercial_license, self.registration_certificate,
            self.fitness_certificate, self.puc,
            self.vehicle_photo_front, self.vehicle_photo_back,
            self.vehicle_photo_left, self.vehicle_photo_right,
            self.panic_button_verification, self.police_verification,
            self.health_insurance, self.term_insurance
        ]:
            if doc:
                docs.append(doc)
        return docs
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "driver_id": self.driver_id,
            "phone_number": self.phone_number,
            "email": self.email,
            "name": self.name,
            "status": self.status.value,
            "phone_verified": self.phone_verified,
            "pan_card": self.pan_card.to_dict() if self.pan_card else None,
            "aadhaar": self.aadhaar.to_dict() if self.aadhaar else None,
            "epic_card": self.epic_card.to_dict() if self.epic_card else None,
            "family_reference_1": self.family_reference_1.to_dict() if self.family_reference_1 else None,
            "family_reference_2": self.family_reference_2.to_dict() if self.family_reference_2 else None,
            "commercial_license": self.commercial_license.to_dict() if self.commercial_license else None,
            "license_experience_years": self.license_experience_years,
            "registration_certificate": self.registration_certificate.to_dict() if self.registration_certificate else None,
            "fitness_certificate": self.fitness_certificate.to_dict() if self.fitness_certificate else None,
            "puc": self.puc.to_dict() if self.puc else None,
            "vehicle_plate_type": self.vehicle_plate_type,
            "vehicle_photo_front": self.vehicle_photo_front.to_dict() if self.vehicle_photo_front else None,
            "vehicle_photo_back": self.vehicle_photo_back.to_dict() if self.vehicle_photo_back else None,
            "vehicle_photo_left": self.vehicle_photo_left.to_dict() if self.vehicle_photo_left else None,
            "vehicle_photo_right": self.vehicle_photo_right.to_dict() if self.vehicle_photo_right else None,
            "panic_button_verified": self.panic_button_verified,
            "panic_button_verification": self.panic_button_verification.to_dict() if self.panic_button_verification else None,
            "police_verification": self.police_verification.to_dict() if self.police_verification else None,
            "health_insurance": self.health_insurance.to_dict() if self.health_insurance else None,
            "term_insurance": self.term_insurance.to_dict() if self.term_insurance else None,
            "daily_hours_worked": self.daily_hours_worked,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Driver":
        """Create from dictionary."""
        def doc_from_dict(doc_data):
            return Document.from_dict(doc_data) if doc_data else None
        
        return cls(
            driver_id=data["driver_id"],
            phone_number=data["phone_number"],
            email=data.get("email"),
            name=data.get("name"),
            status=DriverStatus(data.get("status", "INCOMPLETE")),
            phone_verified=data.get("phone_verified", False),
            pan_card=doc_from_dict(data.get("pan_card")),
            aadhaar=doc_from_dict(data.get("aadhaar")),
            epic_card=doc_from_dict(data.get("epic_card")),
            family_reference_1=doc_from_dict(data.get("family_reference_1")),
            family_reference_2=doc_from_dict(data.get("family_reference_2")),
            commercial_license=doc_from_dict(data.get("commercial_license")),
            license_experience_years=data.get("license_experience_years"),
            registration_certificate=doc_from_dict(data.get("registration_certificate")),
            fitness_certificate=doc_from_dict(data.get("fitness_certificate")),
            puc=doc_from_dict(data.get("puc")),
            vehicle_plate_type=data.get("vehicle_plate_type"),
            vehicle_photo_front=doc_from_dict(data.get("vehicle_photo_front")),
            vehicle_photo_back=doc_from_dict(data.get("vehicle_photo_back")),
            vehicle_photo_left=doc_from_dict(data.get("vehicle_photo_left")),
            vehicle_photo_right=doc_from_dict(data.get("vehicle_photo_right")),
            panic_button_verified=data.get("panic_button_verified", False),
            panic_button_verification=doc_from_dict(data.get("panic_button_verification")),
            police_verification=doc_from_dict(data.get("police_verification")),
            health_insurance=doc_from_dict(data.get("health_insurance")),
            term_insurance=doc_from_dict(data.get("term_insurance")),
            daily_hours_worked=data.get("daily_hours_worked", {}),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            updated_at=data.get("updated_at", datetime.utcnow().isoformat()),
            metadata=data.get("metadata", {})
        )


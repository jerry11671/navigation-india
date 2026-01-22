"""
Premium Feature Entities - Premium filters and IDV (Identity Verification).

Pure business objects for premium service tiers.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class PremiumFilter(str, Enum):
    """Premium filter types."""
    EXTRA_BAG = "ExtraBag"  # Filter for vehicles with large trunk capacity
    GENDER_PREFERENCE = "GenderPreference"  # Match with female-verified drivers
    ELITE_MATCH = "EliteMatch"  # Only broadcast to drivers with 4.8+ rating and Verified Badges


class Gender(str, Enum):
    """Gender enumeration."""
    MALE = "MALE"
    FEMALE = "FEMALE"
    OTHER = "OTHER"


@dataclass
class PremiumFilters:
    """Premium filters for ride requests."""
    extra_bag: bool = False
    gender_preference: Optional[Gender] = None  # If set, only match with this gender
    elite_match: bool = False  # Only 4.8+ rating and Verified Badges
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "extra_bag": self.extra_bag,
            "gender_preference": self.gender_preference.value if self.gender_preference else None,
            "elite_match": self.elite_match
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PremiumFilters":
        """Create from dictionary."""
        gender_pref = None
        if data.get("gender_preference"):
            gender_pref = Gender(data["gender_preference"])
        
        return cls(
            extra_bag=data.get("extra_bag", False),
            gender_preference=gender_pref,
            elite_match=data.get("elite_match", False)
        )


@dataclass
class IDVResult:
    """
    Identity Verification (IDV) result from OCR extraction.
    
    Extracted from Government ID (Aadhaar, PAN, Passport, etc.)
    """
    legal_name: str
    gender: Gender
    id_expiry_date: str  # ISO format
    id_type: str  # AADHAAR, PAN, PASSPORT, etc.
    id_number: str
    date_of_birth: Optional[str] = None
    extracted_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    confidence_score: float = 0.0  # OCR confidence (0.0 to 1.0)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_valid(self) -> bool:
        """Check if ID is not expired."""
        if not self.id_expiry_date:
            return True  # Some IDs don't expire (Aadhaar)
        
        try:
            expiry = datetime.fromisoformat(self.id_expiry_date.replace("Z", "+00:00"))
            return datetime.utcnow() < expiry
        except Exception:
            return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "legal_name": self.legal_name,
            "gender": self.gender.value,
            "id_expiry_date": self.id_expiry_date,
            "id_type": self.id_type,
            "id_number": self.id_number,
            "date_of_birth": self.date_of_birth,
            "extracted_at": self.extracted_at,
            "confidence_score": self.confidence_score,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IDVResult":
        """Create from dictionary."""
        return cls(
            legal_name=data["legal_name"],
            gender=Gender(data["gender"]),
            id_expiry_date=data["id_expiry_date"],
            id_type=data["id_type"],
            id_number=data["id_number"],
            date_of_birth=data.get("date_of_birth"),
            extracted_at=data.get("extracted_at", datetime.utcnow().isoformat()),
            confidence_score=data.get("confidence_score", 0.0),
            metadata=data.get("metadata", {})
        )

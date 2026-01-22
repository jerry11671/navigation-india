"""
Badge Generator Service for Automated Driver Verification.

Generates Verified Driver Badges when all mandatory documents are verified.
Implements the "1-Year Trust" rule.
"""

from typing import List, Optional
from datetime import datetime, timedelta
import uuid

from domain.badge_entities import DriverBadge, BadgeStatus, DocumentType
from domain.interfaces import IRepository, ILogger


class BadgeGenerator:
    """
    Automated badge generation service.
    
    Generates Verified Driver Badges with 1-year expiry when all mandatory documents are verified.
    """
    
    # Mandatory documents required for badge generation
    MANDATORY_DOCUMENTS = [
        DocumentType.LICENSE,
        DocumentType.RC,
        DocumentType.INSURANCE,
        DocumentType.PAN,
        DocumentType.AADHAAR
    ]
    
    def __init__(self, repo: IRepository, logger: ILogger):
        """
        Initialize BadgeGenerator.
        
        Args:
            repo: Repository adapter for storing badges
            logger: Logger instance
        """
        self.repo = repo
        self.logger = logger
    
    def generate_badge(
        self,
        driver_id: str,
        verified_documents: List[DocumentType],
        generated_by: str = "compliance-audit"
    ) -> Optional[DriverBadge]:
        """
        Generate a Verified Driver Badge if all mandatory documents are verified.
        
        Args:
            driver_id: Driver identifier
            verified_documents: List of verified document types
            generated_by: Agent that triggered badge generation
            
        Returns:
            DriverBadge if generated, None if mandatory documents missing
        """
        # Check if all mandatory documents are verified
        verified_set = set(verified_documents)
        mandatory_set = set(self.MANDATORY_DOCUMENTS)
        
        if not mandatory_set.issubset(verified_set):
            missing = mandatory_set - verified_set
            self.logger.warning(
                f"Cannot generate badge for driver {driver_id}: "
                f"Missing mandatory documents: {', '.join(doc.value for doc in missing)}"
            )
            return None
        
        # Create badge with 1-year expiry
        badge = DriverBadge.create_new(
            driver_id=driver_id,
            verified_documents=verified_documents,
            generated_by=generated_by
        )
        
        # Store badge in repository
        try:
            self.repo.save_badge(driver_id, badge)
            self.logger.info(
                f"Badge generated for driver {driver_id}: "
                f"badge_id={badge.badge_id}, expires={badge.expiry_date}"
            )
            return badge
        except Exception as e:
            self.logger.error(f"Failed to save badge for driver {driver_id}: {e}")
            return None
    
    def check_badge_validity(self, driver_id: str) -> Optional[DriverBadge]:
        """
        Check if driver has a valid active badge.
        
        Args:
            driver_id: Driver identifier
            
        Returns:
            DriverBadge if valid, None otherwise
        """
        try:
            badge = self.repo.get_badge(driver_id)
            if not badge:
                return None
            
            # Check if badge is expired
            expiry_date = datetime.fromisoformat(badge.expiry_date.replace("Z", "+00:00"))
            if datetime.utcnow() >= expiry_date:
                badge.status = BadgeStatus.EXPIRED
                self.repo.save_badge(driver_id, badge)
                self.logger.warning(f"Badge expired for driver {driver_id}")
                return None
            
            return badge if badge.status == BadgeStatus.ACTIVE else None
        except Exception as e:
            self.logger.error(f"Failed to check badge validity for driver {driver_id}: {e}")
            return None
    
    def revoke_badge(self, driver_id: str, reason: str) -> bool:
        """
        Revoke a driver's badge (e.g., due to compliance violation).
        
        Args:
            driver_id: Driver identifier
            reason: Reason for revocation
            
        Returns:
            True if revoked successfully
        """
        try:
            badge = self.repo.get_badge(driver_id)
            if badge:
                badge.status = BadgeStatus.SUSPENDED
                self.repo.save_badge(driver_id, badge)
                self.logger.warning(f"Badge revoked for driver {driver_id}: {reason}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Failed to revoke badge for driver {driver_id}: {e}")
            return False



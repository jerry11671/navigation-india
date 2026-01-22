"""
Blocker Service for Compliance-Based Access Control.

Implements hard blocking of endpoints when driver compliance status is SUSPENDED_COMPLIANCE.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime

from domain.badge_entities import DriverComplianceStatus, DocumentType, DocumentStatus
from domain.interfaces import IRepository, ILogger


class BlockerService:
    """
    Service for blocking driver access based on compliance status.
    
    Implements BAU killswitch for expired documents.
    """
    
    # Endpoints that should be blocked for suspended drivers
    BLOCKED_ENDPOINTS = [
        "/submit_bid",
        "/accept_bid",
        "/driver/accept_ride",
        "/driver/start_trip"
    ]
    
    def __init__(self, repo: IRepository, logger: ILogger):
        """
        Initialize BlockerService.
        
        Args:
            repo: Repository adapter
            logger: Logger instance
        """
        self.repo = repo
        self.logger = logger
    
    def check_driver_status(self, driver_id: str) -> DriverComplianceStatus:
        """
        Check driver compliance status.
        
        Args:
            driver_id: Driver identifier
            
        Returns:
            DriverComplianceStatus
        """
        try:
            # Get driver documents
            documents = self.repo.get_driver_documents(driver_id)
            if not documents:
                return DriverComplianceStatus.PENDING_VERIFICATION
            
            # Check for expired documents
            current_time = datetime.utcnow()
            has_expired = False
            expired_document = None
            
            for doc in documents:
                expiry_date = datetime.fromisoformat(doc.expiry_date.replace("Z", "+00:00"))
                if current_time >= expiry_date:
                    has_expired = True
                    expired_document = doc
                    # Update document status
                    doc.status = DocumentStatus.EXPIRED
                    self.repo.save_document(driver_id, doc)
                    break
            
            if has_expired:
                # Set driver status to SUSPENDED_COMPLIANCE
                self.repo.update_driver_compliance_status(
                    driver_id,
                    DriverComplianceStatus.SUSPENDED_COMPLIANCE
                )
                self.logger.critical(
                    f"Driver {driver_id} suspended: {expired_document.document_type.value} expired "
                    f"on {expired_document.expiry_date}"
                )
                return DriverComplianceStatus.SUSPENDED_COMPLIANCE
            
            # Check badge validity
            badge = self.repo.get_badge(driver_id)
            if not badge or badge.status != "ACTIVE":
                return DriverComplianceStatus.EXPIRED_BADGE
            
            return DriverComplianceStatus.ACTIVE
            
        except Exception as e:
            self.logger.error(f"Failed to check driver status for {driver_id}: {e}")
            return DriverComplianceStatus.PENDING_VERIFICATION
    
    def is_blocked(self, driver_id: str, endpoint: str) -> tuple[bool, Optional[str]]:
        """
        Check if driver is blocked from accessing an endpoint.
        
        Args:
            driver_id: Driver identifier
            endpoint: Endpoint path
            
        Returns:
            Tuple of (is_blocked, action_message)
        """
        status = self.check_driver_status(driver_id)
        
        if status == DriverComplianceStatus.SUSPENDED_COMPLIANCE:
            # Get expired document for action message
            documents = self.repo.get_driver_documents(driver_id)
            expired_doc = next(
                (doc for doc in documents if doc.status == DocumentStatus.EXPIRED),
                None
            )
            
            if expired_doc:
                action_message = (
                    f"Access Denied: Your {expired_doc.document_type.value} has expired. "
                    f"| Action: Upload the renewed document to resume ride-taking."
                )
            else:
                action_message = (
                    "Access Denied: Your compliance status is suspended. "
                    "| Action: Contact support or upload required documents."
                )
            
            return True, action_message
        
        if status == DriverComplianceStatus.EXPIRED_BADGE:
            return True, (
                "Access Denied: Your Verified Driver Badge has expired. "
                "| Action: Complete document verification to renew your badge."
            )
        
        return False, None
    
    def get_blocked_endpoints(self, driver_id: str) -> List[str]:
        """
        Get list of blocked endpoints for a driver.
        
        Args:
            driver_id: Driver identifier
            
        Returns:
            List of blocked endpoint paths
        """
        status = self.check_driver_status(driver_id)
        
        if status in (DriverComplianceStatus.SUSPENDED_COMPLIANCE, DriverComplianceStatus.EXPIRED_BADGE):
            return self.BLOCKED_ENDPOINTS
        
        return []



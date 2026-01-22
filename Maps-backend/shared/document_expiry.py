"""
Document Expiry Extraction and Warning Logic.

Extracts expiry dates from driver documents and generates warnings.
"""

from typing import List, Optional
from datetime import datetime, timedelta

from domain.badge_entities import DocumentRecord, DocumentType, DocumentStatus
from domain.registration_entities import Driver, Document
from domain.interfaces import IRepository, ILogger


def extract_document_expiry_date(document: Optional[Document]) -> Optional[str]:
    """
    Extract expiry date from document metadata.
    
    Args:
        document: Document entity
        
    Returns:
        Expiry date in ISO format, or None if not found
    """
    if not document:
        return None
    
    # Check metadata for expiry_date
    if hasattr(document, 'metadata') and document.metadata:
        expiry_date = document.metadata.get('expiry_date')
        if expiry_date:
            return expiry_date
    
    # Check if document has expiry_date attribute
    if hasattr(document, 'expiry_date') and document.expiry_date:
        return document.expiry_date
    
    return None


def map_registration_document_to_badge_type(doc_name: str) -> Optional[DocumentType]:
    """
    Map registration document name to badge DocumentType.
    
    Args:
        doc_name: Document name from registration (e.g., 'commercial_license')
        
    Returns:
        Badge DocumentType or None
    """
    mapping = {
        'commercial_license': DocumentType.LICENSE,
        'registration_certificate': DocumentType.RC,
        'fitness_certificate': DocumentType.FITNESS,
        'puc': DocumentType.PUC,
        'pan_card': DocumentType.PAN,
        'aadhaar': DocumentType.AADHAAR,
        'health_insurance': DocumentType.HEALTH_INSURANCE,
        'term_insurance': DocumentType.TERM_INSURANCE,
        'police_verification': DocumentType.POLICE_VERIFICATION
    }
    return mapping.get(doc_name)


def extract_and_store_document_expiries(
    driver: Driver,
    repo: IRepository,
    logger: ILogger
) -> List[DocumentType]:
    """
    Extract expiry dates from driver documents and store as DocumentRecord.
    
    Also checks for expiry warnings (30 days, 7 days).
    
    Args:
        driver: Driver entity
        repo: Repository adapter
        logger: Logger instance
        
    Returns:
        List of verified DocumentType for badge generation
    """
    verified_documents = []
    current_time = datetime.utcnow()
    
    # Map of document attribute names to DocumentType
    document_map = {
        'commercial_license': (driver.commercial_license, DocumentType.LICENSE),
        'registration_certificate': (driver.registration_certificate, DocumentType.RC),
        'fitness_certificate': (driver.fitness_certificate, DocumentType.FITNESS),
        'puc': (driver.puc, DocumentType.PUC),
        'pan_card': (driver.pan_card, DocumentType.PAN),
        'aadhaar': (driver.aadhaar, DocumentType.AADHAAR),
        'health_insurance': (driver.health_insurance, DocumentType.HEALTH_INSURANCE),
        'term_insurance': (driver.term_insurance, DocumentType.TERM_INSURANCE),
        'police_verification': (driver.police_verification, DocumentType.POLICE_VERIFICATION)
    }
    
    for doc_attr_name, (document, doc_type) in document_map.items():
        if not document:
            continue
        
        # Extract expiry date
        expiry_date_str = extract_document_expiry_date(document)
        if not expiry_date_str:
            logger.warning(
                f"Driver {driver.driver_id}: {doc_type.value} missing expiry date"
            )
            continue
        
        try:
            expiry_date = datetime.fromisoformat(expiry_date_str.replace("Z", "+00:00"))
        except Exception as e:
            logger.error(
                f"Driver {driver.driver_id}: Invalid expiry date format for {doc_type.value}: {e}"
            )
            continue
        
        # Calculate days until expiry
        days_until_expiry = (expiry_date - current_time).days
        
        # Determine document status
        if current_time >= expiry_date:
            status = DocumentStatus.EXPIRED
        elif days_until_expiry <= 7:
            status = DocumentStatus.CRITICAL
        elif days_until_expiry <= 30:
            status = DocumentStatus.EXPIRING_SOON
        else:
            status = DocumentStatus.VALID
        
        # Create DocumentRecord
        document_record = DocumentRecord(
            document_type=doc_type,
            document_id=getattr(document, 'document_id', f"{doc_type.value}-{driver.driver_id}"),
            file_path=getattr(document, 'file_path', ''),
            issue_date=getattr(document, 'issue_date', None),
            expiry_date=expiry_date_str,
            uploaded_at=getattr(document, 'uploaded_at', datetime.utcnow().isoformat()),
            verified_at=datetime.utcnow().isoformat(),
            verified_by="compliance-audit",
            status=status
        )
        
        # Store document record
        try:
            repo.save_document(driver.driver_id, document_record)
            
            # Add to verified documents if valid and mandatory
            mandatory_docs = [
                DocumentType.LICENSE, DocumentType.RC, DocumentType.PAN, DocumentType.AADHAAR
            ]
            if status == DocumentStatus.VALID:
                if doc_type in mandatory_docs:
                    verified_documents.append(doc_type)
                elif doc_type in [DocumentType.HEALTH_INSURANCE, DocumentType.TERM_INSURANCE]:
                    # Track health and term insurance separately
                    verified_documents.append(doc_type)
            
            # Log warnings
            if status == DocumentStatus.EXPIRING_SOON:
                logger.warning(
                    f"Driver {driver.driver_id}: {doc_type.value} expiring in {days_until_expiry} days "
                    f"(30-day warning threshold)"
                )
            elif status == DocumentStatus.CRITICAL:
                logger.critical(
                    f"Driver {driver.driver_id}: {doc_type.value} expiring in {days_until_expiry} days "
                    f"(7-day critical threshold)"
                )
            elif status == DocumentStatus.EXPIRED:
                logger.critical(
                    f"Driver {driver.driver_id}: {doc_type.value} EXPIRED on {expiry_date_str}"
                )
        except Exception as e:
            logger.error(
                f"Failed to save document record for driver {driver.driver_id}, "
                f"document {doc_type.value}: {e}"
            )
    
    return verified_documents


def get_document_expiry_warnings(
    driver_id: str,
    repo: IRepository,
    logger: ILogger
) -> List[dict]:
    """
    Get active expiry warnings for a driver (30 days, 7 days).
    
    Args:
        driver_id: Driver identifier
        repo: Repository adapter
        logger: Logger instance
        
    Returns:
        List of warning dictionaries
    """
    warnings = []
    documents = repo.get_driver_documents(driver_id)
    current_time = datetime.utcnow()
    
    for doc in documents:
        try:
            expiry_date = datetime.fromisoformat(doc.expiry_date.replace("Z", "+00:00"))
            days_until_expiry = (expiry_date - current_time).days
            
            if days_until_expiry <= 30 and days_until_expiry > 0:
                warning_level = "CRITICAL" if days_until_expiry <= 7 else "EXPIRING_SOON"
                message = (
                    f"Your {doc.document_type.value} is expiring in {days_until_expiry} days. "
                    f"Please renew to continue driving."
                )
                
                warnings.append({
                    "document_type": doc.document_type.value,
                    "document_id": doc.document_id,
                    "expiry_date": doc.expiry_date,
                    "days_until_expiry": days_until_expiry,
                    "warning_level": warning_level,
                    "message": message
                })
            elif days_until_expiry <= 0:
                warnings.append({
                    "document_type": doc.document_type.value,
                    "document_id": doc.document_id,
                    "expiry_date": doc.expiry_date,
                    "days_until_expiry": days_until_expiry,
                    "warning_level": "EXPIRED",
                    "message": f"Your {doc.document_type.value} has expired. Please renew immediately."
                })
        except Exception as e:
            logger.error(f"Error processing document expiry for driver {driver_id}: {e}")
    
    return warnings

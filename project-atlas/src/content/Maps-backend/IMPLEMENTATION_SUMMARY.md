# Driver Verification and Badge Lifecycle System - Implementation Summary

## Overview
This document summarizes the implementation of the automated Driver Verification and Badge Lifecycle system for the Navigate monorepo.

## ✅ Completed Implementations

### 1. Automated Badge Generation (1-Year Trust Rule)
**Location**: `agents/compliance-audit/main.py`

- **Trigger**: BadgeGenerator is triggered when compliance-audit verifies all mandatory documents (License, RC, Insurance, PAN, Aadhaar)
- **Badge Metadata**: 
  - `IssueDate`: Current timestamp when badge is generated
  - `ExpiryDate`: Current Date + 365 days (hardcoded 1-year trust rule)
- **Badge State**: Stored in driver's profile metadata and in repository via `save_badge()`
- **Implementation**: Updated `run_compliance_audit()` to:
  - Extract and store document expiry dates
  - Check for all mandatory documents
  - Generate badge if all documents verified
  - Update driver status from PENDING_VERIFICATION to ACTIVE
  - Store badge info in driver metadata

### 2. Document Expiry & Warning Logic
**Location**: `agents/compliance-audit/document_expiry.py`

- **Record Extraction**: `extract_and_store_document_expiries()` extracts and stores `ExpiryDate` for every document
- **Warning Thresholds**:
  - **30 Days Out**: Sets document status to `EXPIRING_SOON` (yellow warning)
  - **7 Days Out**: Sets document status to `CRITICAL` (high-priority notification)
  - **On Expiry**: Sets document status to `EXPIRED` and triggers suspension
- **Storage**: All document expiry dates stored as `DocumentRecord` in repository

### 3. BAU Killswitch (Hard Blocking)
**Location**: `agents/gateway/main.py`

- **BlockerService Integration**: 
  - Initialized in gateway lifespan
  - Checks driver compliance status before forwarding requests
- **Hard Block Implementation**:
  - Blocks `/submit_bid` and `/accept_bid` endpoints for drivers with `SUSPENDED_COMPLIANCE` status
  - Returns HTTP 403 Forbidden with action message
  - Action message: "Access Denied: Your [Document Name] has expired. | Action: Upload the renewed document to resume ride-taking."
- **Implementation**: Added compliance check in `proxy_request()` middleware

### 4. Driver Status Endpoint
**Location**: `agents/registration-driver/main.py`

- **Endpoint**: `GET /driver/{driver_id}/status`
- **Response**: `DriverComplianceStatusResponse` with:
  - `compliance_status`: Overall compliance status
  - `badge`: Badge information (issue_date, expiry_date, status)
  - `documents`: All driver documents with expiry dates
  - `expiry_warnings`: Active warnings (30 days, 7 days)
  - `blocked_endpoints`: List of blocked endpoints if suspended
  - `action_required`: Action message for driver
  - `audit_trail`: Badge generation and verification history
- **Swagger Documentation**: Comprehensive OpenAPI documentation with examples

### 5. Repository Methods
**Location**: `adapters/repositories/redis_repo.py`

**Required Methods** (to be added at end of file):
- `save_badge(driver_id, badge)`: Save driver badge
- `get_badge(driver_id)`: Get driver badge
- `save_document(driver_id, document)`: Save document record with expiry
- `get_driver_documents(driver_id)`: Get all documents for driver
- `update_driver_compliance_status(driver_id, status)`: Update compliance status
- `get_driver_compliance_status(driver_id)`: Get compliance status

**Note**: These methods need to be manually added to `adapters/repositories/redis_repo.py`. See the implementation code below.

## 📋 Required Manual Steps

### Step 1: Add Repository Methods
Add the following methods to `adapters/repositories/redis_repo.py` at the end of the class (after line 684):

```python
    # Badge and compliance methods
    def save_badge(self, driver_id: str, badge: DriverBadge) -> None:
        """Save driver badge to repository."""
        try:
            badge_key = f"badge:{driver_id}"
            badge_data = badge.dict()
            
            redis_data = {}
            for key, value in badge_data.items():
                if isinstance(value, (dict, list)):
                    redis_data[key] = json.dumps(value)
                elif value is None:
                    redis_data[key] = ""
                else:
                    redis_data[key] = str(value)
            
            self._client.hset(badge_key, mapping=redis_data)
            
            # Index by status
            status_index = f"badge:status:{badge.status.value}"
            self._client.sadd(status_index, driver_id)
            
            logger.info(f"Badge saved for driver {driver_id}: {badge.badge_id}")
        except RedisError as e:
            logger.error(f"Redis error saving badge for driver {driver_id}: {e}")
            raise
    
    def get_badge(self, driver_id: str) -> Optional[DriverBadge]:
        """Get driver badge by driver ID."""
        try:
            badge_key = f"badge:{driver_id}"
            badge_data = self._client.hgetall(badge_key)
            
            if not badge_data:
                return None
            
            # Parse nested structures
            parsed_data = {}
            for key, value in badge_data.items():
                if key in ["verified_documents"]:
                    try:
                        parsed_data[key] = json.loads(value) if value else []
                    except (json.JSONDecodeError, TypeError):
                        parsed_data[key] = []
                else:
                    parsed_data[key] = value if value else None
            
            return DriverBadge(**parsed_data)
        except (RedisError, KeyError, ValueError) as e:
            logger.error(f"Redis error getting badge for driver {driver_id}: {e}")
            return None
    
    def save_document(self, driver_id: str, document: DocumentRecord) -> None:
        """Save document record with expiry tracking."""
        try:
            doc_key = f"document:{driver_id}:{document.document_type.value}"
            doc_data = document.dict()
            
            redis_data = {}
            for key, value in doc_data.items():
                if isinstance(value, (dict, list)):
                    redis_data[key] = json.dumps(value)
                elif value is None:
                    redis_data[key] = ""
                else:
                    redis_data[key] = str(value)
            
            self._client.hset(doc_key, mapping=redis_data)
            
            # Index by driver
            driver_docs_index = f"driver:documents:{driver_id}"
            self._client.sadd(driver_docs_index, doc_key)
            
            # Index by status
            status_index = f"document:status:{document.status.value}"
            self._client.sadd(status_index, doc_key)
            
            logger.debug(f"Document saved: {document.document_type.value} for driver {driver_id}")
        except RedisError as e:
            logger.error(f"Redis error saving document for driver {driver_id}: {e}")
            raise
    
    def get_driver_documents(self, driver_id: str) -> List[DocumentRecord]:
        """Get all documents for a driver."""
        try:
            driver_docs_index = f"driver:documents:{driver_id}"
            doc_keys = self._client.smembers(driver_docs_index)
            
            documents = []
            for doc_key in doc_keys:
                doc_data = self._client.hgetall(doc_key)
                
                if doc_data:
                    parsed_data = {}
                    for key, value in doc_data.items():
                        if key in ["metadata"]:
                            try:
                                parsed_data[key] = json.loads(value) if value else {}
                            except (json.JSONDecodeError, TypeError):
                                parsed_data[key] = {}
                        else:
                            parsed_data[key] = value if value else None
                    
                    try:
                        documents.append(DocumentRecord(**parsed_data))
                    except (KeyError, ValueError) as e:
                        logger.warning(f"Error parsing document {doc_key}: {e}")
            
            return documents
        except RedisError as e:
            logger.error(f"Redis error getting documents for driver {driver_id}: {e}")
            return []
    
    def update_driver_compliance_status(self, driver_id: str, status: DriverComplianceStatus) -> None:
        """Update driver compliance status."""
        try:
            compliance_key = f"compliance:{driver_id}"
            self._client.hset(compliance_key, "status", status.value)
            self._client.hset(compliance_key, "updated_at", datetime.utcnow().isoformat())
            
            # Index by status
            status_index = f"compliance:status:{status.value}"
            self._client.sadd(status_index, driver_id)
            
            logger.info(f"Compliance status updated for driver {driver_id}: {status.value}")
        except RedisError as e:
            logger.error(f"Redis error updating compliance status for driver {driver_id}: {e}")
            raise
    
    def get_driver_compliance_status(self, driver_id: str) -> Optional[DriverComplianceStatus]:
        """Get driver compliance status."""
        try:
            compliance_key = f"compliance:{driver_id}"
            status_value = self._client.hget(compliance_key, "status")
            
            if not status_value:
                return None
            
            return DriverComplianceStatus(status_value)
        except (RedisError, ValueError) as e:
            logger.error(f"Redis error getting compliance status for driver {driver_id}: {e}")
            return None
```

### Step 2: Update Imports
Ensure `adapters/repositories/redis_repo.py` has these imports at the top:

```python
from datetime import datetime
from domain.badge_entities import DriverBadge, DocumentRecord, DriverComplianceStatus
```

## 🎯 Feature Summary Table

| Feature | Logic/Threshold | Action on Expiry | Internal Visibility |
|---------|----------------|------------------|---------------------|
| Verified Badge | Valid for 365 Days | Badge disappears from Profile | Logged in Master Audit |
| License / RC | Per Document Expiry | Hard Block (Cannot Bid) | Alert to Supervisor Agent |
| Insurance | Per Document Expiry | Hard Block (Cannot Bid) | Logged for Insurance Audit |
| Term Policy | Per Document Expiry | Commission reverts to Standard | Treasurer recalculates 10% Fee |

## 🔍 Testing Checklist

1. **Badge Generation**:
   - [ ] Upload all mandatory documents (License, RC, Insurance, PAN, Aadhaar)
   - [ ] Verify badge is generated automatically
   - [ ] Check badge expiry date is 365 days from issue date
   - [ ] Verify badge stored in driver metadata

2. **Document Expiry Warnings**:
   - [ ] Upload document with expiry 25 days away (should show yellow warning)
   - [ ] Upload document with expiry 5 days away (should show critical warning)
   - [ ] Verify warnings appear in `/driver/{driver_id}/status` endpoint

3. **Hard Blocking**:
   - [ ] Upload expired document
   - [ ] Verify driver cannot access `/submit_bid`
   - [ ] Verify driver cannot access `/accept_bid`
   - [ ] Check action message is displayed correctly

4. **Driver Status Endpoint**:
   - [ ] Call `GET /driver/{driver_id}/status`
   - [ ] Verify all fields are populated correctly
   - [ ] Check audit trail includes badge generation events
   - [ ] Verify document expiry warnings are included

## 📝 Notes

- The system automatically runs compliance audits daily at 2 AM
- Badge generation happens automatically when all mandatory documents are verified
- Document expiry warnings are calculated in real-time
- Hard blocking is enforced at the gateway level before requests reach internal services
- All compliance actions are logged in the audit trail

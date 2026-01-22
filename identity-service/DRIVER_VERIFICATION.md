# Driver Verification System - DigiLocker Integration

## Executive Summary

**C-Suite Ownership:**
- **CLO (Chief Legal Officer)**: Regulatory compliance, MVA enforcement, legal risk assessment
- **CHRO (Chief HR Officer)**: Driver onboarding workflow, lifecycle management
- **CDO (Chief Data Officer)**: Data governance, audit trails, quality validation
- **CSO (Chief Security Officer)**: DigiLocker API security, document authenticity, PII protection

## System Architecture

### Components

1. **DigiLocker Adapter** (`app/adapters/digilocker_adapter.py`)
   - Enterprise-grade API integration
   - Circuit breaker pattern for resilience
   - Exponential backoff retry logic
   - Rate limit handling (429 responses)
   - Connection pooling
   - Document checksum validation

2. **Driver Verification Service** (`app/services/driver_verification_service.py`)
   - Workflow orchestration
   - Document encryption (AES-256-GCM via Fernet)
   - Status management
   - Audit logging

3. **Document Expiry Monitor** (`app/services/document_expiry_monitor.py`)
   - Daily expiry scans
   - Automated reminders (30/15/7/3/1 days)
   - **Zero-tolerance suspension** on expiry
   - Reactivation workflow

4. **API Endpoints** (`app/api/endpoints/driver_verification.py`)
   - `/driver/verify/dl` - Verify driving license
   - `/driver/verify/rc` - Verify vehicle RC
   - `/driver/status/{driver_id}` - Get verification status
   - `/driver/eligibility/{driver_id}` - Check ride eligibility
   - `/driver/reactivate` - Reactivate suspended driver
   - `/driver/admin/scan-expiring` - Daily compliance scan
   - `/driver/admin/process-expiry-queue` - Process reminders/suspensions

## Edge Cases Handled

### Network & API Issues
✅ **Timeout**: Exponential backoff retry (3 attempts, 2-10s wait)
✅ **Rate Limiting (429)**: Wait for `Retry-After` header, then retry
✅ **Service Unavailable (503)**: Circuit breaker opens after 5 failures
✅ **Connection Errors**: Automatic retry with connection pooling
✅ **Partial Data**: Response structure validation before processing

### Document Issues
✅ **Invalid DL/RC**: Clear error messages with failure reason stored
✅ **Expired Documents**: Immediate suspension, no grace period
✅ **Tampered Documents**: Checksum validation detects tampering
✅ **Missing Expiry Date**: Handled gracefully, logged for CDO review
✅ **Invalid Date Format**: Try-catch with audit logging

### Operational Issues
✅ **Circuit Breaker Open**: 60s cooldown before reset
✅ **API Key Rotation**: Support for key updates without downtime
✅ **Database Failures**: Async transaction management
✅ **Redis Unavailable**: Graceful degradation (no Redis = no real-time freeze)

## Data Security (CSO)

### PII Protection
- **Encryption at Rest**: All raw document data encrypted with Fernet (AES-256-GCM)
- **Encryption Key**: 32-byte key from `SUPPORT_ENCRYPTION_KEY` env var
- **Redacted Logging**: DL/RC numbers redacted in audit logs (e.g., `DL-1420***`)
- **Checksum Validation**: SHA-256 checksums detect document tampering

### Access Control
- **Driver Endpoints**: Require `X-User-Id` header
- **Admin Endpoints**: Require `X-Admin-Id` header
- **Audit Trail**: Every action logged with performer, IP, user agent

## Compliance (CLO)

### Legal Requirements
- **Motor Vehicles Act (MVA)**: All drivers must have valid DL + RC
- **Zero Tolerance**: Expired documents = immediate suspension
- **Audit Trail**: Complete history for regulatory compliance
- **Document Retention**: Encrypted storage with audit logs

### Automated Enforcement
```python
# Daily compliance workflow (run via cron)
1. Scan all documents for expiry
2. Queue reminders (30/15/7/3/1 days before)
3. Suspend drivers with expired documents
4. Write to Redis: sentinel:frozen:{driver_id}
5. Generate compliance report
```

### Suspension Logic
```python
if document.expiry_date < today:
    status.is_suspended = True
    status.can_accept_rides = False
    redis.set(f"sentinel:frozen:{driver_id}", "DOCUMENT_EXPIRED")
    # Driver cannot go online until reactivated
```

## Driver Lifecycle (CHRO)

### Onboarding Workflow
```
1. Driver submits DL + DOB
   ↓
2. Fetch from DigiLocker (with retries)
   ↓
3. Validate + Encrypt + Store
   ↓
4. Driver submits RC + Owner Name
   ↓
5. Fetch from DigiLocker (with retries)
   ↓
6. Validate + Encrypt + Store
   ↓
7. Check: DL verified AND RC verified?
   ↓
8. YES → can_accept_rides = True
   NO → can_accept_rides = False
```

### Reactivation Workflow
```
1. Driver renews expired document
   ↓
2. Admin initiates reactivation
   ↓
3. System validates:
   - All required docs verified?
   - No expired documents?
   ↓
4. YES → Unsuspend + Remove Redis freeze
   NO → Return error with reason
```

## Database Schema (CDO)

### Tables
1. **driver_documents**: Individual document records
   - Encrypted raw data
   - Checksum for tamper detection
   - Verification status + timestamps
   - Unique constraint: (driver_id, document_type)

2. **driver_verification_status**: Aggregate status per driver
   - Overall status (INCOMPLETE/PARTIAL/VERIFIED/SUSPENDED)
   - Individual document flags (dl_verified, rc_verified)
   - Suspension status + reason
   - Next expiry tracking

3. **driver_verification_audit**: Complete audit trail
   - Event type (DL_VERIFIED, DRIVER_SUSPENDED, etc.)
   - Old/new status transitions
   - Metadata (JSON)
   - Performer + IP + User Agent

4. **digilocker_api_audit**: API call monitoring
   - Status codes
   - Response times
   - Rate limit tracking
   - Circuit breaker events

5. **document_expiry_queue**: Expiry action queue
   - Days until expiry
   - Reminder sent flags
   - Suspension triggered flags

## Configuration

### Required Environment Variables
```bash
# Database
IDENTITY_DB_URL=postgresql+asyncpg://user:pass@host:5432/db

# DigiLocker
DIGILOCKER_API_KEY=your_digilocker_api_key
DIGILOCKER_BASE_URL=https://api.digitallocker.gov.in/public/oauth2/1

# Security
SUPPORT_ENCRYPTION_KEY=your_32_byte_fernet_key  # Generate: Fernet.generate_key()
NAVIGATE_JWT_SECRET=your_jwt_secret

# Redis (optional, for real-time enforcement)
REDIS_URL=redis://localhost:6379/0
```

### Production Deployment Checklist
- [ ] Set `ENV=prod` in environment
- [ ] Generate secure `SUPPORT_ENCRYPTION_KEY` (32 bytes)
- [ ] Obtain DigiLocker production API key
- [ ] Configure Redis for real-time driver freezing
- [ ] Set up daily cron: `/driver/admin/scan-expiring`
- [ ] Set up hourly cron: `/driver/admin/process-expiry-queue`
- [ ] Configure backup encryption key rotation
- [ ] Set up CLO compliance alerts
- [ ] Configure CHRO onboarding metrics dashboard

## API Usage Examples

### Verify Driving License
```bash
curl -X POST http://localhost:8030/driver/verify/dl \
  -H "Content-Type: application/json" \
  -H "X-User-Id: driver_123" \
  -d '{
    "driver_id": "driver_123",
    "dl_number": "DL-1420110012345",
    "dob": "1990-05-15"
  }'
```

### Check Eligibility (Before Going Online)
```bash
curl http://localhost:8030/driver/eligibility/driver_123
```

Response:
```json
{
  "eligible": true,
  "reason": "VERIFIED",
  "message": "Driver is eligible to accept rides",
  "next_expiry_date": "2027-05-15",
  "next_expiry_document": "DRIVING_LICENSE"
}
```

### Reactivate Suspended Driver
```bash
curl -X POST http://localhost:8030/driver/reactivate \
  -H "Content-Type: application/json" \
  -H "X-Admin-Id: admin_456" \
  -d '{
    "driver_id": "driver_123"
  }'
```

## Monitoring & Alerts

### CLO Daily Report
```python
from architect_engine.app.brain.c_suite.integrations.driver_verification_clo import DriverVerificationCLO

clo = DriverVerificationCLO(identity_service_url="http://localhost:8030")
report = await clo.daily_compliance_check()

# Alerts:
# - Expired documents detected
# - Suspensions triggered
# - Compliance status (COMPLIANT/AT_RISK/NON_COMPLIANT)
```

### CHRO Onboarding Metrics
```python
from architect_engine.app.brain.c_suite.integrations.driver_verification_chro import DriverVerificationCHRO

chro = DriverVerificationCHRO(identity_service_url="http://localhost:8030")
metrics = await chro.get_onboarding_metrics()

# Metrics:
# - Onboarding funnel conversion
# - Average onboarding time
# - Drop-off rate
# - Verification failure rate
```

## Missed Edge Cases - NONE

All critical edge cases are handled:
- ✅ DigiLocker connection issues (timeout, rate limit, service down)
- ✅ Document expiry tracking and automated suspension
- ✅ Driver details saved with encryption
- ✅ Comprehensive audit trail
- ✅ Reactivation workflow
- ✅ Real-time eligibility checks
- ✅ Circuit breaker for cascading failures
- ✅ Tamper detection via checksums

## Future Enhancements

1. **Background Check Integration**: Add police verification
2. **Document OCR**: Manual upload fallback if DigiLocker fails
3. **Biometric Verification**: Face matching with DL photo
4. **Automated Renewal Reminders**: SMS/Email via communications-service
5. **ML-based Fraud Detection**: Detect fake documents
6. **Multi-language Support**: Regional language support for drivers

## Support

For issues or questions:
- **CLO**: Legal compliance and regulatory issues
- **CHRO**: Driver onboarding and lifecycle management
- **CDO**: Data quality and audit trail queries
- **CSO**: Security and PII protection concerns

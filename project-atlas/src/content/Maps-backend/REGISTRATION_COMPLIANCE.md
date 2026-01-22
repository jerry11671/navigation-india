# Registration and Compliance System

## Overview

Production-ready registration and compliance system for Navigate monorepo with Indian regulatory compliance.

## Architecture

### 1. Registration Passenger Agent (`/agents/registration-passenger`)

**Purpose**: Handles rider/passenger registration, phone OTP verification, and basic KYC.

#### Features
- Phone OTP verification (6-digit code)
- Passenger profile management
- Basic KYC document upload
- Status tracking: `UNVERIFIED` → `VERIFIED` → `KYC_PENDING` → `KYC_COMPLETE`

#### API Endpoints
- `POST /otp/send` - Send OTP to phone number
- `POST /otp/verify` - Verify OTP code
- `POST /register` - Register new passenger
- `POST /kyc/upload` - Upload KYC document
- `GET /passenger/{passenger_id}` - Get passenger details

### 2. Registration Driver Agent (`/agents/registration-driver`)

**Purpose**: Multi-stage state machine onboarding for drivers with partial saves.

#### State Machine
```
INCOMPLETE → PENDING_VERIFICATION → ACTIVE → SUSPENDED
```

#### Mandatory Documents (Indian Compliance)

**Identity Documents:**
- PAN Card (required)
- Aadhaar Card (required, EPIC card as fallback)
- 2 Family Member References (name + phone)

**License:**
- Commercial Driving License (CDL)
- Minimum 2+ years experience validation

**Vehicle Documents:**
- Registration Certificate (RC) - **Must be Commercial Yellow Plate**
- Fitness Certificate (with expiry date)
- PUC Certificate (Pollution Under Control, with expiry date)

**Vehicle Condition:**
- 4-angle vehicle photos (Front, Back, Left, Right) - mandatory for condition audit

**Safety:**
- Panic/SOS Button Installation Verification (with photo proof)

#### Partial Save Support
- Frontend can send data from different screens
- Backend performs partial saves at each stage
- Status automatically updates based on completeness

#### API Endpoints
- `POST /register` - Register new driver
- `POST /identity/upload` - Upload identity documents (partial save)
- `POST /license/upload` - Upload commercial license
- `POST /vehicle/upload` - Upload vehicle documents (RC, Fitness, PUC)
- `POST /vehicle/photos/upload` - Upload vehicle condition photos (4 angles)
- `POST /safety/verify` - Verify panic button installation
- `GET /driver/{driver_id}` - Get driver registration status

### 3. Compliance Audit Agent (`/agents/compliance-audit`)

**Purpose**: Daily background worker that scans for document gaps and compliance violations.

#### Daily Audit Schedule
- Runs automatically at **2 AM daily** (cron job)
- Can be manually triggered via `POST /audit/run`

#### Compliance Checks

**1. Insurance Gap Logic:**
- **Health Insurance**: Minimum ₹5L coverage required
- **Term Insurance**: Minimum ₹10L coverage required
- Severity: `NON_BLOCKING_WARNING` (until hard deadline)
- Logged for future enforcement

**2. Suspension Logic:**
- **Immediate Suspension** if:
  - Commercial Driving License expired
  - Fitness Certificate expired
  - PUC Certificate expired
  - Police Verification Certificate expired (annual requirement)
- Status change: `ACTIVE` → `SUSPENDED`

**3. Capacity Logic:**
- Flags drivers exceeding **12 aggregate hours** of work per day (regulatory limit)
- Severity: `BLOCKING`
- Prevents further ride assignments

**4. Police Verification:**
- Annual requirement (valid for 365 days)
- Missing or expired certificate triggers suspension

#### Compliance Issue Types
- `INSURANCE_GAP` - Missing or insufficient insurance
- `DOCUMENT_EXPIRED` - Expired mandatory documents
- `CAPACITY_EXCEEDED` - Daily work hours exceeded
- `MISSING_DOCUMENT` - Required document not uploaded
- `POLICE_VERIFICATION_EXPIRED` - Police verification expired

## Data Patterns

### File Storage
- Uses `IStorageAdapter` (LocalFileSystemAdapter or S3Adapter)
- Files stored at: `drivers/{driver_id}/{category}/{document_type}_{timestamp}.{ext}`
- Only **file paths** and **metadata** stored in database
- Document metadata includes:
  - Document ID (PAN number, Aadhaar number, etc.)
  - Expiry date (ISO format)
  - Issue date (ISO format)
  - Verification status

### Pydantic Models
All upload stages use strictly typed Pydantic models:
- `IdentityDocumentUpload` - Identity documents
- `LicenseDocumentUpload` - License with experience validation
- `VehicleDocumentUpload` - Vehicle documents with plate type validation
- `VehiclePhotoUpload` - Vehicle condition photos
- `SafetyVerificationUpload` - Panic button verification

## Security

1. **File Storage**: Files stored via `IStorageAdapter` (can switch between local/S3)
2. **Metadata Only**: Database stores only file paths and document metadata
3. **Type Safety**: Pydantic models prevent data corruption
4. **Partial Saves**: State machine ensures data integrity during multi-stage onboarding

## Usage Examples

### Register Driver
```bash
# 1. Register driver
POST /register
{
  "phone_number": "+919876543210",
  "email": "driver@example.com",
  "name": "John Doe"
}

# 2. Upload identity documents (partial save)
POST /identity/upload
- pan_file: <file>
- pan_number: "ABCDE1234F"
- aadhaar_file: <file>
- aadhaar_number: "1234 5678 9012"
- family_ref1_file: <file>
- family_ref1_name: "Jane Doe"
- family_ref1_phone: "+919876543211"

# 3. Upload license
POST /license/upload
- license_file: <file>
- license_number: "DL1234567890"
- license_issue_date: "2020-01-15"
- experience_years: 5

# 4. Upload vehicle documents
POST /vehicle/upload
- rc_file: <file>
- rc_number: "MH12AB1234"
- plate_type: "COMMERCIAL_YELLOW"
- fitness_file: <file>
- fitness_expiry: "2025-12-31"
- puc_file: <file>
- puc_expiry: "2024-12-31"

# 5. Upload vehicle photos (4 angles)
POST /vehicle/photos/upload
- photo_angle: "FRONT"
- photo_file: <file>
# Repeat for BACK, LEFT, RIGHT

# 6. Verify panic button
POST /safety/verify
- panic_button_installed: true
- verification_file: <file>
```

### Compliance Audit
```bash
# Manual trigger
POST /audit/run

# Check health
GET /health
```

## Environment Variables

```bash
# Repository
REPO_TYPE=REDIS  # or MOCK

# Storage
STORAGE_TYPE=LOCAL  # or S3
STORAGE_BASE_PATH=/data

# Redis
REDIS_HOST=Maps-redis
REDIS_PORT=6379
REDIS_USERNAME=gateway
REDIS_PASSWORD=gateway_psk_2024!secure
```

## Integration with Clean Architecture

All agents use:
- **Dependency Injection** via `ServiceFactory`
- **Domain Interfaces** (`IRepository`, `IStorageAdapter`, `ILogger`)
- **Domain Entities** (`Passenger`, `Driver`, `Document`, `ComplianceIssue`)
- **No direct infrastructure dependencies**

This ensures 100% infrastructure independence and easy testing with mock adapters.


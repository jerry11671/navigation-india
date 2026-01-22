# Navigate Unified Swagger Documentation System

## Overview

Comprehensive OpenAPI/Swagger documentation system with actor-based grouping, detailed endpoint documentation, and edge case handling.

## Architecture

### 1. Actor-Based Grouping

All endpoints are organized into logical sections:

#### 🚴 Rider Journey
- **Matchmaker**: Ride requests, bid acceptance
- **Promotions**: Offer application for riders
- **Registration-Passenger**: Rider registration and KYC

#### 🚗 Driver Journey
- **Matchmaker**: Bid submission
- **Registration-Driver**: Driver onboarding
- **Compliance-Audit**: Document validation and monitoring

#### 💰 Financial Engine
- **Treasurer**: Payment processing, invoicing
- **Razorpay**: Payment link generation
- **Zoho Books**: Invoice creation
- **Cancellation**: Penalty processing and distribution

#### 🧠 System Intelligence
- **Strategist**: Supply/demand analysis
- **Supervisor**: Health monitoring
- **Archivist**: Data archiving
- **Gateway**: API gateway services

#### 📊 Offer Management
- **Offer Management**: Offer creation and metrics

### 2. Logic-First Endpoint Documentation

Every endpoint includes:

#### Detailed Summary
- Explains specific business logic
- Examples: "The 3km Radius Rule", "The 120s Auction Expiry"
- Context for why the endpoint exists

#### Workflow Steps (HATEOAS)
- Explicitly documents "Following Steps" after response
- Example: "On 201 Created from /request_ride, the system triggers the Matchmaker Agent. The Rider must now poll /get_bids."

#### Sample Request/Response
- Realistic JSON payloads
- India-specific examples:
  - IST timestamps: `"2024-06-15T10:00:00+05:30"`
  - INR values: `250.0`
  - Indian coordinates: `{"lat": 28.6139, "lon": 77.2090}` (New Delhi)
  - PAN numbers: `"ABCDE1234F"`
  - License numbers: `"DL1234567890"`

### 3. Deep Exception & Edge Case Handling

All relevant endpoints document HTTP status codes:

#### 403 (Radius Breach)
- **Description**: "Driver is > 3km from pickup."
- **Example Response**:
  ```json
  {
    "error": "OUT_OF_RADIUS",
    "distance_km": 3.5,
    "limit_km": 3.0,
    "message": "Driver is 3.5km away, exceeds 3.0km limit"
  }
  ```

#### 406 (Compliance Block)
- **Description**: "Driver missing mandatory RC/Insurance or documents expired."
- **Example Response**:
  ```json
  {
    "error": "COMPLIANCE_BLOCK",
    "reason": "Commercial Driving License expired",
    "expiry_date": "2024-01-15",
    "required_action": "Renew license and update documents"
  }
  ```

#### 409 (Race Condition)
- **Description**: "Ride already accepted by another driver (Atomic Lua Lock)."
- **Example Response**:
  ```json
  {
    "error": "STATUS_CONFLICT",
    "message": "Ride already accepted by another driver",
    "current_status": "BOOKED",
    "conflict_type": "ATOMIC_LOCK"
  }
  ```

#### 402 (Payment Required)
- **Description**: "Previous 10% cancellation penalty unpaid."
- **Example Response**:
  ```json
  {
    "error": "PAYMENT_REQUIRED",
    "outstanding_penalty": 50.0,
    "currency": "INR",
    "message": "Please clear outstanding cancellation penalty before booking new rides"
  }
  ```

#### 422 (Validation)
- **Description**: "Invalid Indian Geo-coordinates or Malformed PAN/License number."
- **Example Response**:
  ```json
  {
    "error": "VALIDATION_ERROR",
    "message": "Malformed coordinates or invalid data",
    "details": [
      {
        "field": "pickup.lat",
        "message": "Latitude 45.0 is outside India's bounds (8.4 to 37.6)",
        "type": "value_error"
      }
    ]
  }
  ```

#### 410 (Gone)
- **Description**: "Ride has expired (120-second atomic auction window elapsed)."
- **Example Response**:
  ```json
  {
    "error": "RIDE_EXPIRED",
    "message": "Ride auction expired after 120 seconds",
    "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
    "expired_at": "2024-06-15T10:02:00Z"
  }
  ```

### 4. Agent-Specific Metadata

#### Matchmaker
- **120-Second TTL Logic**: Documented in `/request_ride` endpoint
- **Background Watchdog**: Explained in health check endpoint
- **3km Radius Rule**: Detailed in `/submit_bid` endpoint
- **Atomic Lua Lock**: Explained in `/accept_bid` endpoint

#### Treasurer
- **90/10 Split-Payment Logic**: Documented in cancellation penalty endpoints
- **10% Cancellation Fee (Max ₹100)**: Explained in cancellation processing
- **Payment Queue Processing**: Documented in payment endpoints
- **Webhook Processing**: Explained in Razorpay webhook endpoint

#### Treasurer (Titanium Pricing & Fintech)

Titanium introduces additional **Treasurer-direct** endpoints (host port 8002) for:

- **Fare rules**: `/fares`, `/fares/display`, `/fares/simulate`
- **Titanium subscription plans**: `/subscriptions/plans`
- **Payout operations**: `/payout/*`

These endpoints currently live in `agents/treasurer/main.py` and are intended for admin tooling and internal ops.

#### Compliance-Audit
- **Daily Audit Triggers**: Documented in `/audit/run` endpoint
- **Document Expiry Thresholds**: Explained in audit logic
- **Insurance Gap Detection**: Documented in compliance checks
- **Capacity Violation**: Explained in capacity monitoring

#### Archivist
- **Data Movement**: Explained how data moves from Redis to JSONL logs
- **RPOPLPUSH Pattern**: Documented in processing logic
- **Batch Writing**: Explained in archiving workflow
- **Crash Recovery**: Documented in startup logic

### 5. Global Implementation

#### FastAPI openapi_tags
- All agents use `get_openapi_config()` from `shared/openapi_config.py`
- Tags automatically assigned based on agent name
- Consistent grouping across all services

#### Pydantic Model Descriptions
- All models include detailed `description` fields
- Field-level descriptions with examples
- Validation rules documented in descriptions

#### Custom docs/architecture Route
- Serves `ARCHITECTURE.md` as HTML within Swagger UI
- Accessible at `/docs/architecture`
- Markdown converted to HTML with styling

## Usage

### Accessing Swagger UI

Each agent exposes Swagger UI at:
- Local: `http://localhost:8000/docs`
- Docker: `http://{agent-name}:8000/docs`

### Direct Treasurer access (Titanium)

Treasurer is also exposed externally (docker-compose host port mapping):

- `http://localhost:8002`

This is used by the admin panel for Titanium management.

## ⚠️ Titanium-specific documentation gaps / risk notes

These are not fixes; they are explicit visibility items for developers.

### Error shaping

- Some Titanium endpoints use broad `except Exception` and return `HTTPException(status_code=400, detail=str(e))`.
  - This can leak internal details in error messages.
  - Standardized error codes are not consistently applied.

### Missing global middleware alignment

- The implementation guide recommends `request_id_middleware` and `pii_safe_exception_handler`, but Treasurer Titanium routes do not explicitly opt into them.
  - If the agent does not globally register these handlers, you may see inconsistent error formats.

### Auth model clarity

- Titanium admin endpoints use role extraction from JWT (or dev bypass), but they are not routed through the Gateway.
  - Ensure production deployments either:
    - restrict Treasurer direct exposure, or
    - enforce a uniform auth boundary.

### Architecture Documentation

Access architecture docs within Swagger:
- `GET /docs/architecture` - Returns HTML version of ARCHITECTURE.md

### Common Responses

All agents reference common response schemas:
- `403_RadiusBreach`
- `406_ComplianceBlock`
- `409_RaceCondition`
- `402_PaymentRequired`
- `422_Validation`
- `410_Gone`

## Example Endpoint Documentation

### Matchmaker - POST /request_ride

**Summary**: Create a new ride request

**Description**:
- Explains price surge application
- Documents 120-second TTL logic
- Describes geospatial indexing
- Coordinate validation rules

**Following Steps (HATEOAS)**:
1. On 201 Created: System triggers Matchmaker Agent, Rider should poll `/get_bids`
2. Within 120 seconds: Drivers can submit bids
3. After 120 seconds: Ride expires if no bid accepted

**Example Request**:
```json
{
  "pickup": {"lat": 28.6139, "lon": 77.2090},
  "dropoff": {"lat": 28.5355, "lon": 77.3910},
  "price": 250.0
}
```

**Example Response**:
```json
{
  "uuid": "123e4567-e89b-12d3-a456-426614174000",
  "price": 275.0,
  "status": "OPEN"
}
```

**Responses**:
- 201: Created
- 422: Validation error (invalid coordinates)

## Benefits

1. **Actor-Based Navigation**: Easy to find endpoints by user journey
2. **Business Logic Clarity**: Understand why endpoints exist
3. **Workflow Guidance**: Know what to do after each response
4. **Edge Case Awareness**: All error scenarios documented
5. **India-Specific Examples**: Realistic test data for Indian market
6. **Consistent Structure**: Same format across all agents


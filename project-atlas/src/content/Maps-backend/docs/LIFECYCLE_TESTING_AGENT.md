# Lifecycle Testing Agent - Implementation Documentation

## Overview

The Lifecycle Testing Agent is a comprehensive QA automation tool that audits the end-to-end ride process, verifying regulatory compliance and business logic at each stage of the ride lifecycle.

## Architecture

### Agent Structure
- **Location**: `agents/automation-testing/`
- **Main File**: `main.py`
- **Dependencies**: FastAPI, httpx, pydantic

### Key Components

1. **Test Scenarios**: Modular test functions for different ride lifecycle stages
2. **Mock User Creation**: Dynamic generation of test passengers and drivers
3. **Agent Call Tracking**: Complete audit trail of all agent interactions
4. **Compliance Verification**: Regulatory checks at each lifecycle stage
5. **Audit Reporting**: JSON reports sent to Supervisor agent

## Test Scenarios

### 1. End-to-End Ride Completion

**Flow**:
1. Create mock passenger and driver via registration agents
2. Initiate ride request via Gateway
3. Monitor bid-calibration for dynamic price generation
4. Wait for 15s profit-squeeze loop
5. Verify matchmaker logic for driver assignment within 3km geofence
6. Simulate ride start and end
7. Verify treasurer handles payment processing
8. Ensure archivist moves transaction to cold storage

**Compliance Checks**:
- **Request Stage**: Valid coordinates within India bounds, initial base fare
- **Auction Stage**: Surge multiplier ≤ 1.5x, commission squeeze logic
- **Matching Stage**: Distance ≤ 3km, gender-gate compliance (if applicable)
- **Completion Stage**: Driver payout ≥ 80%, data localization

### 2. Cancellation & Penalty Auditing

**Flow**:
1. Initiate successful match via matchmaker
2. Trigger cancellation from passenger side after 5 minutes (simulated)
3. Verify penalty calculation (₹100 or 10% per Indian guidelines)
4. Verify compliance-audit flags if exceeds daily threshold

**Compliance Checks**:
- **Penalty Calculation**: 10% of fare, capped at ₹100
- **Penalty Accuracy**: Exact calculation verification
- **Audit Flags**: Daily cancellation threshold monitoring

## Dynamic Runtime Logic

### Timestamp Injection
- **Peak Hour Testing**: Uses 8 AM - 10 AM or 5 PM - 7 PM timestamps
- **Standard Night Rate**: Uses 11 PM - 5 AM timestamps
- **Dynamic Surge**: Tests different surge multipliers based on time

### Role Switching
- **Admin-3 Role**: Can change surge config mid-test (future enhancement)
- **Passenger Role**: Verifies price changes reflect in real-time

## Compliance Verification

### Lifecycle Stage Compliance Checks

| Lifecycle Stage | Agents Tested | Key Verification Metric |
|----------------|---------------|-------------------------|
| Request | Gateway, Strategist, Geo | Valid coordinates and initial base fare |
| Auction | Bid-Calibration, Redis Cache | Commission squeeze and 1.5x surge cap |
| Matching | Matchmaker, Geospatial | Gender-gate compliance and radius accuracy |
| Cancellation | Cancellation, Treasurer | Penalty calculation accuracy (Max ₹100) |
| Completion | Treasurer, Invoice, Archivist | Driver 80% payout and data localization |

### Compliance Status
- **PASS**: All checks passed
- **FAIL**: One or more checks failed
- **WARNING**: Non-critical issues detected

## Audit Reporting

### Report Format
```json
{
  "scenario_name": "End-to-End Ride Completion",
  "test_id": "e2e-abc123",
  "agents_involved": ["gateway", "matchmaker", "bid-calibration", ...],
  "regulatory_compliance_status": "PASS",
  "started_at": "2024-01-15T10:00:00Z",
  "completed_at": "2024-01-15T10:05:30Z",
  "compliance_details": {
    "request": {"status": "PASS", "message": "Valid coordinates..."},
    "auction": {"status": "PASS", "message": "Commission squeeze..."},
    "matching": {"status": "PASS", "message": "Gender-gate compliance..."},
    "completion": {"status": "PASS", "message": "Driver 80% payout..."}
  },
  "agent_calls": [
    {
      "agent": "gateway",
      "endpoint": "/api/matchmaker/request_ride",
      "method": "POST",
      "status": 201,
      "timestamp": "2024-01-15T10:00:05Z",
      "duration_ms": 125.5
    },
    ...
  ],
  "errors": [],
  "warnings": [],
  "metrics": {
    "total_duration_seconds": 330.5,
    "peak_hour": false,
    "final_fare": 275.0,
    "surge_multiplier": 1.1
  }
}
```

### Supervisor Integration
- Reports automatically sent to `POST /monitoring/test-audit` on Supervisor
- Stored in Redis with 7-day TTL for historical tracking
- Audit log maintains last 1000 test results

## API Endpoints

### `POST /test/end-to-end`
Run end-to-end ride completion test.

**Parameters**:
- `peak_hour` (bool): Test with peak hour timestamps (default: false)

**Response**: Audit report with compliance status

### `POST /test/cancellation`
Run cancellation and penalty auditing test.

**Response**: Audit report with penalty verification

### `GET /test/results/{test_id}`
Get detailed test result by ID.

**Response**: Complete test result with audit trail

### `GET /test/audit-trail`
Get step-by-step trace of every agent call.

**Response**: Complete audit trail of all agent interactions

## Usage Examples

### Run End-to-End Test
```bash
curl -X POST "http://automation-testing:8000/test/end-to-end?peak_hour=false"
```

### Run Cancellation Test
```bash
curl -X POST "http://automation-testing:8000/test/cancellation"
```

### Get Test Result
```bash
curl "http://automation-testing:8000/test/results/e2e-abc123"
```

### Get Audit Trail
```bash
curl "http://automation-testing:8000/test/audit-trail"
```

## Compliance Rules

### Regulatory Compliance
1. **Surge Cap**: Maximum 1.5x (MoRTH 2020 Guidelines)
2. **Penalty Cap**: Maximum ₹100 (10% of fare)
3. **Driver Payout**: Minimum 80% of fare
4. **Geofence**: Maximum 3km radius for driver matching
5. **Coordinates**: Must be within India bounds (Lat: 8.4-37.6, Lon: 68.7-97.2)

### Business Logic Compliance
1. **Profit Squeeze**: Commission reduction by 0.5% after 15s timeout
2. **Gender Gate**: Lady Driver requests require verified female passengers
3. **Cancellation Threshold**: Daily cancellation limit per user
4. **Data Localization**: All transactions archived to cold storage

## Error Handling

### Test Failures
- Errors are captured in `errors` array
- Test continues to completion even with errors
- Compliance status reflects overall test health

### Agent Unavailability
- Timeout handling (60s default)
- Graceful degradation
- Error logging with full context

## Future Enhancements

1. **Role Switching**: Admin-3 config changes mid-test
2. **Face Recognition**: Selfie verification testing
3. **Load Testing**: Concurrent ride scenario testing
4. **Performance Metrics**: P99 latency tracking
5. **Regression Testing**: Automated daily test runs

## Integration with CI/CD

### Recommended Usage
- **Pre-deployment**: Run all test scenarios
- **Post-deployment**: Smoke tests
- **Scheduled**: Daily compliance audits
- **On-demand**: Manual testing via API

## Conclusion

The Lifecycle Testing Agent provides comprehensive end-to-end testing of the ride lifecycle with detailed compliance verification and audit reporting. All test results are automatically sent to the Supervisor agent for monitoring and historical tracking.

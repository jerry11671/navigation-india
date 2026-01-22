# Navigate BAU (Business As Usual) Implementation Guide

## Overview

Comprehensive "Stop-on-Failure" BAU logic with circuit breakers, atomic handoffs, and resilience packets across all agents.

## Architecture

### 1. Circuit Breaker Pattern

#### Implementation
- **Location**: `shared/circuit_breaker.py`
- **States**: CLOSED (normal), OPEN (failing), HALF_OPEN (testing recovery)
- **Configuration**: 
  - Failure threshold: 5 failures
  - Success threshold: 2 successes (in half-open)
  - Timeout: 60 seconds

#### Usage
```python
from shared.circuit_breaker import get_circuit_breaker, CircuitBreakerOpenError

# Get circuit breaker
redis_circuit = get_circuit_breaker("redis", logger=logger)

# Check if open
if redis_circuit.is_open():
    raise HTTPException(status_code=500, detail=create_fail_safe_response(...))

# Execute with circuit breaker
result = await redis_circuit.call_async(get_redis)
```

### 2. Atomic Handoffs (RPOPLPUSH)

#### Implementation
- **Location**: `shared/atomic_handoff.py`
- **Pattern**: RPOPLPUSH ensures tasks remain in processing queue if agent crashes
- **Recovery**: On startup, agents recover items from processing queue

#### Usage
```python
from shared.atomic_handoff import (
    atomic_pop_from_queue,
    mark_task_complete,
    move_to_recovery_queue,
    recover_processing_queue
)

# Atomic pop (moves to processing queue)
data = await atomic_pop_from_queue(
    "payment_queue",
    "processing_payment",
    timeout=1,
    trace_id=trace_id
)

# Mark complete
await mark_task_complete("processing_payment", trace_id=trace_id)

# Move to recovery queue on failure
await move_to_recovery_queue(
    "processing_payment",
    "Financial_Recovery_Queue",
    data,
    "Razorpay circuit breaker open",
    trace_id
)
```

### 3. Resilience Packets

#### Implementation
- **Location**: `shared/resilience.py`
- **Status Values**: FAIL_SAFE, DEGRADED, HEALTHY
- **Standard Format**: All fail-safe responses follow same structure

#### Usage
```python
from shared.resilience import (
    create_fail_safe_response,
    create_degraded_response,
    generate_trace_id,
    ErrorCodes
)

# Create fail-safe response
response = create_fail_safe_response(
    ErrorCodes.NAV_REDIS_DOWN,
    "We've paused this process to protect your data.",
    "Please wait 2 minutes or return to Home.",
    trace_id,
    "matchmaker",
    "redis"
)
```

### 4. BAU Flows

#### 🚴 Rider Journey
**Agents**: Matchmaker, Promotions, Registration-Passenger

**Logic**: 
1. Validate Identity (Registration-Passenger)
2. Check 3km Radius (Matchmaker)
3. Apply 'Max-of-Both' Promo (Promotions)
4. Create Auction (Matchmaker)

**Fail-Safe**: 
- If Promo logic fails, stop ride request and ask user to remove promo
- If Redis down, return FAIL_SAFE response

#### 🚗 Driver Journey
**Agents**: Matchmaker, Registration-Driver, Compliance-Audit

**Logic**: 
1. Verify License/RC (Registration-Driver)
2. Check Daily 12h Work Limit (Compliance-Audit)
3. Allow 3km Bidding (Matchmaker)

**Fail-Safe**: 
- If Compliance Audit detects expired insurance, lock `/bid` endpoint immediately
- Return 406 Compliance Block with action to upload documents

#### 💰 Financial Flow
**Agents**: Treasurer, Cancellation, Zoho, Razorpay

**Logic**: 
1. Calculate 10% Penalty (max ₹100) (Cancellation)
2. Split 90/10 via Razorpay Route (Treasurer)
3. Generate Zoho Invoice (Treasurer)

**Fail-Safe**: 
- **CRITICAL**: If Razorpay fails, DO NOT generate Zoho Invoice
- Stop and move to `Financial_Recovery_Queue`
- Return FAIL_SAFE response

#### 🧠 Governance
**Agents**: Supervisor, Strategist, Archivist, Gateway

**Logic**: 
1. Monitor Heartbeats (Supervisor)
2. Calculate Surge (Strategist)
3. Move data to Permanent Logs (Archivist)

**Fail-Safe**: 
- If any governance agent fails, continue with degraded monitoring
- Log CRITICAL but don't stop core operations

## Error & Action Mappings

### 403 (Radius Breach)
- **Error**: "Driver is > 3km from pickup location"
- **Action**: "View Map"
- **Endpoint**: `/map`
- **User Message**: "Please move closer to the pickup location"

### 406 (Compliance Block)
- **Error**: "Expired License or missing documents"
- **Action**: "Upload Document"
- **Endpoint**: `/documents/upload`
- **User Message**: "Please upload your valid documents to continue"

### 409 (Race Condition)
- **Error**: "Double booking detected (atomic lock)"
- **Action**: "Refresh Bids"
- **Endpoint**: `/bids/refresh`
- **User Message**: "This ride was already accepted. Please refresh to see available rides"

### 402 (Payment Required)
- **Error**: "Outstanding cancellation penalty unpaid"
- **Action**: "Pay Penalty"
- **Endpoint**: `/payment/penalty`
- **User Message**: "Please clear your outstanding penalty to book new rides"

### 422 (Validation Error)
- **Error**: "Invalid coordinates or malformed data"
- **Action**: "Retry Request"
- **Endpoint**: None
- **User Message**: "Please check your input and try again"

### 500 (Fail-Safe)
- **Error**: "Service stopped to protect data integrity"
- **Action**: "Wait 2 minutes or return to Home"
- **Endpoint**: `/`
- **User Message**: "We've paused this process to protect your data."

## Production Logging Standards

### BAU Break Logging
```python
from shared.logger import log_bau_break

log_bau_break(
    ErrorCodes.NAV_REDIS_DOWN,
    "Redis unavailable - cannot process bid",
    "matchmaker",
    "redis",
    trace_id
)
```

**Output**: 
```
CRITICAL: BAU BREAK: NAV_REDIS_DOWN | Service: matchmaker | Dependency: redis | Message: Redis unavailable - cannot process bid | TraceID: TRACE_ABC123
```

### Handoff Success Logging
```python
from shared.logger import log_handoff_success

log_handoff_success("matchmaker", "treasurer", trace_id)
```

**Output**: 
```
INFO: Handoff Success: matchmaker -> treasurer (trace_id: TRACE_ABC123)
```

## Swagger Documentation Updates

### BAU Prerequisites
Every endpoint now documents:
- What must be true for this to work
- Example: "Redis must be available (circuit breaker will stop if Redis is down)"

### Error & Action Mapping
Every endpoint includes:
- HTTP status code
- Error description
- User-friendly message
- Action to take
- Action endpoint

### Following Steps (HATEOAS)
Every endpoint documents:
- What happens on success
- Next API call to make
- What to do on failure

## Implementation Status

### ✅ Completed
- Circuit breaker module
- Resilience packet utilities
- Atomic handoff utilities
- Matchmaker agent integration
- Treasurer agent integration
- Swagger documentation updates
- Logging standards

### 🔄 In Progress
- Compliance-Audit agent integration
- Registration agents integration
- Remaining agents integration

### 📋 Pending
- End-to-end testing
- Performance monitoring
- Alerting integration

## Testing

### Circuit Breaker Test
```python
# Simulate Redis failure
redis_circuit = get_circuit_breaker("redis", logger=logger)

# Force 5 failures
for i in range(5):
    try:
        redis_circuit.call(lambda: raise ConnectionError())
    except:
        pass

# Circuit should be OPEN
assert redis_circuit.is_open() == True
```

### Atomic Handoff Test
```python
# Push to queue
await atomic_push_to_queue("payment_queue", {"test": "data"})

# Pop atomically (moves to processing)
data = await atomic_pop_from_queue("payment_queue", "processing_payment")

# Simulate crash (don't mark complete)
# On restart, recover
recovered = await recover_processing_queue("processing_payment", "payment_queue")
assert recovered == 1
```

## Monitoring

### Circuit Breaker Metrics
- State (CLOSED/OPEN/HALF_OPEN)
- Failure count
- Success count
- Total requests
- Last failure time

### Handoff Metrics
- Successful handoffs
- Failed handoffs
- Recovery queue length
- Processing queue length

### Resilience Metrics
- FAIL_SAFE responses
- DEGRADED responses
- Error code distribution
- Trace ID tracking


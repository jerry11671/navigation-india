# Architectural Improvements - Implementation Guide

## Quick Start

### 1. Using ResourceProvider (Connection Pooling)

**Before**:
```python
redis = get_redis()  # Shared singleton
```

**After**:
```python
from shared.resource_provider import get_resource_provider

provider = get_resource_provider()
redis_client = provider.get_redis_client("matchmaker", max_connections=50)
```

### 2. Adding Request ID Middleware

**Add to all FastAPI apps**:
```python
from fastapi import FastAPI
from shared.middleware import request_id_middleware, pii_safe_exception_handler

app = FastAPI()
app.add_exception_handler(Exception, pii_safe_exception_handler)
app.middleware("http")(request_id_middleware)
```

### 3. Using Standardized Exceptions

**Before**:
```python
raise HTTPException(status_code=400, detail="Invalid input")
```

**After**:
```python
from shared.exceptions import BusinessRuleViolation

raise BusinessRuleViolation(
    message="Invalid booking window",
    rule_name="max_booking_window_hours",
    details={"requested": 200, "allowed": 168}
)
```

### 4. Using Retry Decorator

```python
from shared.retry import retry

@retry(max_attempts=3, delay=1.0, backoff=2.0)
async def call_external_service():
    # Will retry on transient failures
    pass
```

### 5. Using Atomic Locks

```python
from shared.atomic_locks import AtomicLock
from shared.resource_provider import get_resource_provider

provider = get_resource_provider()
redis = provider.get_redis_client("matchmaker")

lock = AtomicLock(redis, "lock:ride:123", "instance-1", ttl=30)
with lock:
    # Critical section - only one instance can execute
    process_ride()
```

### 6. Implementing Health Checks

```python
from shared.health_check import HealthChecker

@app.get("/health")
async def health_check():
    checker = HealthChecker("matchmaker")
    checker.dependencies.append(checker.check_redis(redis_client))
    return checker.to_dict()
```

### 7. Using Outbox Pattern

**In cancellation agent**:
```python
from shared.outbox import OutboxRepository, OutboxEvent, OutboxStatus

outbox_repo = OutboxRepository(redis_client)

event = OutboxEvent(
    event_id=str(uuid.uuid4()),
    event_type="RideCancelled",
    target_agent="archivist",
    payload={"ride_uuid": ride_uuid, ...},
    status=OutboxStatus.PENDING
)

outbox_repo.save_event(event)
# Outbox-relay will deliver this to archivist
```

## Migration Checklist

- [ ] Update all agents to use ResourceProvider for connections
- [ ] Add request_id_middleware to all FastAPI apps
- [ ] Add pii_safe_exception_handler to all FastAPI apps
- [ ] Replace HTTPException with standardized exceptions
- [ ] Add @retry decorator to external service calls
- [ ] Implement health checks using HealthChecker
- [ ] Update cancellation agent to use outbox pattern
- [ ] Add outbox-relay agent to docker-compose.yml
- [ ] Remove local redis_client.py from agents (if any)
- [ ] Update Gateway to handle standardized exceptions

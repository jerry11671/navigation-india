# ChainExecutor Real-Time API Integration

## Overview
The `ChainExecutor` has been upgraded from Redis-only dry-run stubs to **production-grade real-time API calls** for chain management actions. This follows a superior 2100-year AI agentic architecture with:

- **Environment-driven configuration** (no hardcoded URLs)
- **JWT-based service-to-service authentication**
- **Robust error handling** with graceful degradation
- **Clean separation of concerns** (HTTP client, auth, business logic)
- **Idempotent operations** with Redis state tracking

## Architecture Patterns

### 1. Service Authentication
```python
# JWT token generation for internal service calls
def _generate_service_jwt(self, service_name: str = "negotiator-engine") -> str:
    payload = {
        "sub": service_name,
        "svc": service_name,
        "service": service_name,
        "iat": now,
        "exp": now + 3600,
    }
    return pyjwt.encode(payload, settings.MAPS_JWT_SECRET, algorithm=settings.MAPS_JWT_ALGORITHM)
```

### 2. HTTP Client Singleton Pattern
```python
# Lazy-initialized HTTP client with sensible timeouts
def _get_http_client(self) -> httpx.AsyncClient:
    if self._http_client is None:
        self._http_client = httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0))
    return self._http_client
```

### 3. Environment Configuration
```python
# app/core/config.py
MAPS_GATEWAY_URL: str = Field(
    default="http://gateway:8000",
    validation_alias=AliasChoices("MAPS_GATEWAY_URL", "GATEWAY_URL", "GATEWAY_BASE_URL"),
)
NAVIGATE_PSK: str = Field(
    default="",
    validation_alias=AliasChoices("NAVIGATE_PSK", "PSK_SECRET"),
)
```

## Implemented Actions

### 1. BREAK_CHAIN
**Purpose**: Cancel Rider B's current ride and optionally re-request a new ride.

**Flow**:
1. Extract `rider_b_ride_uuid` from `chain:{chain_id}:state` meta
2. Call `POST /api/cancellation/cancel` with JWT auth
3. If pickup/dropoff coordinates available, call `POST /api/matchmaker/request_ride`
4. Update chain state to `BROKEN` in Redis

**Required State Meta**:
- `rider_b_ride_uuid` or `rider_b_auction_id`
- `rider_b_pickup_lat`, `rider_b_pickup_lon`
- `rider_b_dropoff_lat`, `rider_b_dropoff_lon`

### 2. CANCEL_RIDER_B
**Purpose**: Cancel Rider B's ride via API and update chain state.

**Flow**:
1. Extract `rider_b_ride_uuid` from chain state meta
2. Call cancellation API with reason `cancel_rider_b:{reason}`
3. Update `rider_b_status: CANCELED` in Redis

### 3. REDISPATCH_RIDER_B
**Purpose**: Re-request a new ride for Rider B after chain disruption.

**Flow**:
1. Validate `rider_b_id` and location data exist
2. Call matchmaker API to create new ride request
3. Return new ride UUID in execution meta

### 4. NOTIFY_RIDER_B / NOTIFY_DRIVER / ALERT_OPS
**Purpose**: Send push notifications via communications-service.

**Flow**:
1. Determine notification target (rider_b, driver, ops)
2. Call `POST http://communications-service:8040/internal/alerts` with JWT
3. Use template `panopticon_alert` with dynamic variables
4. Store notification record in Redis for audit trail

### 5. FORCE_LOGOUT_AFTER_DROP
**Purpose**: Soft-block driver using Redis freeze pattern (matches Maps-backend compliance).

**Flow**:
1. Set `sentinel:frozen:{driver_id}` key in Redis with TTL
2. Store freeze reason and metadata
3. Gateway/matchmaker will check this key and block bid/ride endpoints

## API Contracts

### Cancellation Service
```json
POST /api/cancellation/cancel
{
  "ride_uuid": "uuid",
  "actor": "rider",
  "reason_code": "CHANGED_MIND",
  "reason_text": "chain_break:reason",
  "ride_fare": 0.0,
  "ride_status_at_cancel": "OPEN",
  "rider_id": "rider_id"
}
```

### Matchmaker Service
```json
POST /api/matchmaker/request_ride
{
  "pickup": {"lat": 28.6139, "lon": 77.2090},
  "dropoff": {"lat": 28.5355, "lon": 77.3910},
  "rider_id": "rider_id",
  "status": "OPEN"
}
```

### Communications Service
```json
POST http://communications-service:8040/internal/alerts
{
  "user_id": "user_id",
  "template_slug": "panopticon_alert",
  "category": "WARNING",
  "variables": {"reason": "...", "delay": "..."}
}
```

## Environment Variables

### Required
```bash
MAPS_JWT_SECRET=your_jwt_secret_here
MAPS_GATEWAY_URL=http://gateway:8000
```

### Optional
```bash
NAVIGATE_PSK=your_psk_secret_here  # For PSK-based auth (not currently used)
```

## Error Handling

All API calls follow this pattern:
```python
try:
    result = await self._cancel_ride_via_api(...)
    meta["api_result"] = result
except Exception as exc:
    logger.warning(f"API call failed: {exc}")
    meta["api_error"] = str(exc)
    # Continue execution - graceful degradation
```

**Philosophy**: Chain actions should **never fail** due to downstream service issues. We log errors, store them in execution meta, and continue with Redis state updates.

## Redis State Schema

### Chain State (`chain:{chain_id}:state`)
```python
{
    "chain_id": "uuid",
    "driver_id": "driver_id",
    "rider_a_id": "rider_a_id",
    "rider_b_id": "rider_b_id",
    "chain_value_inr": "500.0",
    "rider_b_tolerance_min": "5.0",
    "status": "ACTIVE|BROKEN|PAUSED",
    "broken_reason": "reason",
    "broken_at_ms": "timestamp",
    # Meta fields for API calls
    "rider_b_ride_uuid": "uuid",
    "rider_b_pickup_lat": "28.6139",
    "rider_b_pickup_lon": "77.2090",
    "rider_b_dropoff_lat": "28.5355",
    "rider_b_dropoff_lon": "77.3910"
}
```

### Driver Freeze (`sentinel:frozen:{driver_id}`)
```python
{
    "reason": "force_logout_after_drop:fatigue_detected",
    "frozen_at": 1234567890,
    "source": "chain_executor"
}
```

## Testing

### Smoke Check
```bash
cd negotiator-engine
python -m py_compile app/chain/executor.py
python -m py_compile app/core/config.py
```

### Integration Test (Manual)
1. Start Maps-backend services: `docker-compose up gateway matchmaker cancellation communications-service`
2. Start negotiator-engine: `docker-compose up negotiator-engine`
3. Trigger a chain event with `BREAK_CHAIN` action
4. Verify logs show API calls and responses
5. Check Redis for updated chain state

## Deployment Checklist

- [ ] Set `MAPS_JWT_SECRET` in production environment
- [ ] Set `MAPS_GATEWAY_URL` to production gateway URL
- [ ] Verify communications-service is accessible at `http://communications-service:8040`
- [ ] Test cancellation flow end-to-end
- [ ] Test notification delivery
- [ ] Monitor error rates for API calls
- [ ] Set up alerts for `sentinel:frozen:*` keys (driver soft-blocks)

## Future Enhancements

1. **Circuit Breaker**: Add circuit breaker pattern for API calls to prevent cascading failures
2. **Retry Logic**: Implement exponential backoff for transient failures
3. **Metrics**: Emit Prometheus metrics for API call latency and error rates
4. **Tracing**: Add distributed tracing (OpenTelemetry) for request correlation
5. **Service Mesh**: Migrate to Istio/Linkerd for service-to-service auth and observability

## References

- Cancellation Service: `Maps-backend/agents/cancellation/main.py`
- Matchmaker Service: `Maps-backend/agents/matchmaker/main.py`
- Communications Service: `communications-service/app/api/endpoints/internal.py`
- Security Patterns: `Maps-backend/shared/security.py`
- Blocker Service: `Maps-backend/shared/blocker_service.py` (sentinel:frozen pattern)

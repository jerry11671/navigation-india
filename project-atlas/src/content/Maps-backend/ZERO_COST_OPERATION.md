# Navigate Zero-Cost Operation Guide

## Overview

Complete migration to 100% open-source, self-hosted infrastructure for zero-cost operation.

## Architecture

### Service Provider Abstraction

All services are abstracted via interfaces in `domain/interfaces.py`:
- `IRepository` - Database (Redis Stack or PostgreSQL)
- `IStorageAdapter` - File storage (MinIO, S3, or Local)
- `IGeospatialService` - Routing (OSRM or Haversine)
- `IInvoiceService` - Invoicing (Invoice Ninja or Zoho)
- `IOTPService` - Authentication (PostgreSQL or Supabase)

### Centralized Factory

`shared/factory.py` is the single source of truth for all service instantiations:

```python
from shared.factory import ServiceFactory

# All dependencies created via factory
deps = ServiceFactory.create_all_dependencies("matchmaker")

# Access services
repo = deps["repo"]  # Redis Stack or PostgreSQL
storage = deps["storage"]  # MinIO, S3, or Local
geospatial = deps["geospatial"]  # OSRM or Haversine
invoice = deps["invoice"]  # Invoice Ninja or Zoho
```

## Self-Hosted Services

### 1. Redis Stack
- **Image**: `redis/redis-stack:latest`
- **Ports**: 6379 (API), 8001 (RedisInsight GUI)
- **Config**: `DB_PROVIDER=REDIS_STACK`
- **Cost**: $0 (self-hosted)

### 2. PostgreSQL
- **Image**: `postgres:15-alpine`
- **Port**: 5432
- **Extensions**: PostGIS for geospatial
- **Config**: `DB_PROVIDER=POSTGRES`
- **Cost**: $0 (self-hosted)

### 3. MinIO
- **Image**: `minio/minio:latest`
- **Ports**: 9000 (API), 9001 (Console)
- **Config**: `STORAGE_PROVIDER=MINIO`
- **Cost**: $0 (self-hosted, S3-compatible)

### 4. OSRM
- **Image**: `osrm/osrm-backend:latest`
- **Port**: 5000
- **Map**: India (downloaded automatically)
- **Config**: `GEO_PROVIDER=OSRM`
- **Cost**: $0 (self-hosted)

### 5. Invoice Ninja
- **Image**: `invoiceninja/invoiceninja:latest`
- **Port**: 8080
- **Config**: `INVOICE_PROVIDER=INVOICE_NINJA`
- **Cost**: $0 (self-hosted)

## Environment Configuration

### .env File

```bash
# Database (choose one)
DB_PROVIDER=REDIS_STACK  # or POSTGRES
DATABASE_URL=postgresql://navigate:navigate@postgres:5432/navigate

# Storage (choose one)
STORAGE_PROVIDER=MINIO  # or S3, LOCAL
STORAGE_ENDPOINT=http://minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# Geospatial (choose one)
GEO_PROVIDER=OSRM  # or HAVERSINE
GEO_URL=http://osrm:5000

# Invoice (choose one)
INVOICE_PROVIDER=INVOICE_NINJA  # or ZOHO
INVOICE_API_URL=http://invoice-ninja:80/api/v1

# Auth (choose one)
AUTH_PROVIDER=POSTGRES_FASTAPI  # or SUPABASE_LOCAL, MOCK
```

## BAU Safety Patterns

### Atomic Handoffs

All inter-agent communication uses RPOPLPUSH:

```python
# Task moves atomically from source to processing queue
data = await atomic_pop_from_queue(
    "payment_queue",
    "processing_payment",
    timeout=1
)

# If agent crashes, task remains in processing_payment
# Supervisor recovers on startup
```

### Dependency Health Checks

Every agent checks dependencies on startup:

```python
health_results = await check_dependency_health(service_name, deps, logger)
unhealthy = get_unhealthy_dependencies(health_results)

if unhealthy:
    # Log CRITICAL and enter degraded mode
    # Return 503 System Maintenance response
```

### 503 System Maintenance

When open-source service is unavailable:

```json
{
  "status": "DEGRADED",
  "error_code": "NAV_SYSTEM_MAINTENANCE",
  "message": "System syncing. Please return to Home and try in 2 mins.",
  "action_item": "Auto-Redirect to Home",
  "internal_ref": "TRACE_ID_123",
  "service": "matchmaker",
  "dependencies": ["osrm"]
}
```

## Swagger Documentation

### Logic Labels

All endpoints document internal logic:

- **Distance**: "Distance calculated via self-hosted OSRM engine (fallback: Haversine)"
- **Storage**: "Document uploads use self-hosted MinIO (S3-compatible)"
- **Database**: "Data stored in self-hosted Redis Stack or PostgreSQL"
- **Invoice**: "Invoices generated via self-hosted Invoice Ninja"

### Error/Action Mappings

- **403 (Compliance)**: "Identity/License Expired" -> "Go to Profile > Upload"
- **402 (Financial)**: "Unpaid 10% Cancellation Fee" -> "Clear Dues to Continue"
- **503 (BAU Break)**: "Agent Offline" -> "Auto-Redirect to Home"

## Migration Steps

### 1. Update .env

```bash
# Switch to open-source providers
DB_PROVIDER=REDIS_STACK
STORAGE_PROVIDER=MINIO
GEO_PROVIDER=OSRM
INVOICE_PROVIDER=INVOICE_NINJA
AUTH_PROVIDER=POSTGRES_FASTAPI
```

### 2. Start Services

```bash
docker-compose up -d postgres minio osrm invoice-ninja
```

### 3. Initialize Services

- **MinIO**: Create bucket via console (http://localhost:9001)
- **OSRM**: India map downloads automatically (first run ~10 min)
- **Invoice Ninja**: Configure API token via web UI (http://localhost:8080)
- **PostgreSQL**: Schema auto-initialized via init script

### 4. Restart Agents

```bash
docker-compose restart matchmaker treasurer
```

## Cost Comparison

### Before (Proprietary)
- Google Maps: $0.005/request × 10k requests = $50/month
- AWS S3: $0.023/GB × 100GB = $2.30/month
- Managed Redis: $50/month
- Zoho Books: $10/month
- **Total**: ~$112/month

### After (Open Source)
- OSRM: $0 (self-hosted)
- MinIO: $0 (self-hosted)
- Redis Stack: $0 (self-hosted)
- Invoice Ninja: $0 (self-hosted)
- PostgreSQL: $0 (self-hosted)
- **Total**: $0 (only infrastructure/VPS costs)

## Performance

### OSRM
- Distance calculation: <10ms
- Route calculation: <50ms
- India map: ~500MB (one-time download)

### MinIO
- Upload: Comparable to S3
- Latency: <5ms (local network)
- S3-compatible: 100% API compatibility

### PostgreSQL
- Query performance: Excellent with indexes
- PostGIS: Native geospatial support
- Connection pooling: asyncpg (async)

## Troubleshooting

### OSRM Not Responding
- Check logs: `docker logs navigate-osrm`
- Verify map download completed
- Check disk space (~1GB required)

### MinIO Connection Failed
- Verify endpoint: `http://minio:9000`
- Check credentials in .env
- Access console: `http://localhost:9001`

### PostgreSQL Connection Failed
- Verify DATABASE_URL format
- Check PostGIS extension: `SELECT PostGIS_version();`
- Verify schema initialized

### Invoice Ninja Not Working
- Get API token from web UI
- Set `INVOICE_NINJA_API_TOKEN` in .env
- Verify API URL: `http://invoice-ninja:80/api/v1`

## Benefits

1. **Zero Cost**: No per-request or subscription fees
2. **Full Control**: Self-hosted, no vendor lock-in
3. **Privacy**: All data stays on your infrastructure
4. **Performance**: Local network latency (<5ms)
5. **Scalability**: Scale horizontally as needed
6. **Compliance**: Full control over data residency

## Next Steps

1. **OSRM Setup**: First run downloads India map (~10 min)
2. **MinIO Setup**: Create bucket via console
3. **Invoice Ninja**: Configure via web UI
4. **PostgreSQL**: Schema auto-initialized
5. **Testing**: Run end-to-end tests with open-source stack


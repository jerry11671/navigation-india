# Unified Command Center - Gateway Refactor

## Overview

The Gateway has been refactored into a high-performance, RBAC-gated Unified Command Center with dynamic dependency injection, real-time monitoring, and optimized performance.

## Features

### 1. Dynamic Resource Factory

#### Service Discovery
- **Environment Variables**: Default fallback (e.g., `GRAFANA_URL`, `OFFER_MANAGEMENT_URL`)
- **Consul**: Service registry integration (set `SERVICE_DISCOVERY=CONSUL`)
- **Etcd**: Service registry integration (set `SERVICE_DISCOVERY=ETCD`)
- **Docker DNS**: Final fallback (service_name:8000)

**Usage:**
```python
from shared.service_discovery import ServiceDiscovery

# Get service URL dynamically
url = await ServiceDiscovery.get_service_url("grafana")

# Get all dashboard URLs
dashboards = ServiceDiscovery.get_dashboard_urls()
```

### 2. Zero-Static Swagger

#### Dynamic Swagger Generation
- Swagger HTML generated dynamically based on authenticated admin's JWT
- Role-based navigation bar injection
- DOM sanitization based on permissions

**Access:**
```
GET /docs
Authorization: Bearer <JWT_TOKEN>
```

**Role-Based Navigation:**
- **Admin-1**: No navigation (document validation only)
- **Admin-2**: Grafana, Offers, Vehicle Config (read-only)
- **Admin-3**: All dashboards (full access)

### 3. Performance-Optimized Real-Time Monitoring

#### Prometheus Live Queries
- Uses Grafana's Live API for real-time metrics
- Debounced updates (2 seconds) to reduce browser CPU usage
- Server-Sent Events (SSE) for streaming

**Endpoints:**
```
GET /monitoring/live/traffic?query=rate(maps_ride_requests_total[5m])&interval=2
GET /monitoring/system/health?agent_name=matchmaker
```

**Features:**
- Lightweight data stream (no polling)
- Debounced UI updates (2 seconds)
- Resource guardrails to limit re-renders

### 4. Manual Validation & Notification Engine (Admin-1)

#### Document Validation Portal
- **Lazy-Loading UI**: MinIO pre-signed URLs (10-minute expiry)
- **Single Endpoint**: `POST /verify/process` handles Approve/Reject/Request-Info
- **SSE Stream**: `GET /validation/queue/stream` for real-time updates

**Endpoints:**
```
GET /documents/{document_id}/url?bucket=documents
POST /verify/process?document_id=xxx&status=approved&notes=...
GET /validation/queue/stream
```

**Notification Hook:**
- On `Request-Info`, triggers async background task
- Sends Push/SMS via Notification Agent
- UI remains responsive (non-blocking)

### 5. RBAC & Dashboard Tunneling

#### SSO Proxy for Grafana
- Reverse-proxy logic handles authentication headers
- Role-based access control:
  - **Admin-3**: Editor access
  - **Admin-2**: Viewer access
  - **Admin-1**: No access (403)

**Endpoint:**
```
GET /grafana/{path:path}
Authorization: Bearer <JWT_TOKEN>
```

#### Adaptive Rendering
- Swagger UI JavaScript sanitizes DOM based on role
- Admin-1: Offer Management and Vehicle Config buttons removed
- Admin-2/3: Full navigation bar

### 6. BAU Performance Requirements

#### Compression
- Gzip compression for all dashboard assets
- Automatic compression via `CompressionMiddleware`

#### Caching
- Swagger UI template cached (1 hour)
- Dynamic links updated in real-time
- VPS infrastructure changes reflected instantly

## Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────┐
│                  Unified Command Center                  │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   RBAC       │  │   Service    │  │  Prometheus  │ │
│  │   Module     │  │  Discovery   │  │ Live Queries │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Swagger    │  │     SSE      │  │   MinIO       │ │
│  │  Generator   │  │   Stream     │  │ Pre-signed   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Grafana    │  │ Notification │  │ Compression  │ │
│  │   SSO Proxy  │  │   Background │  │  & Caching   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## API Endpoints

### Unified Command Center

| Endpoint | Method | Description | Access |
|----------|--------|-------------|--------|
| `/docs` | GET | Dynamic Swagger UI | All (role-based) |
| `/validation/queue/stream` | GET | SSE stream for validation queue | Admin-1, Admin-3 |
| `/verify/process` | POST | Process validation (Approve/Reject/Request-Info) | Admin-1, Admin-3 |
| `/documents/{id}/url` | GET | MinIO pre-signed URL | Admin-1, Admin-3 |
| `/grafana/{path}` | * | Grafana SSO proxy | Admin-2, Admin-3 |
| `/monitoring/live/traffic` | GET | Live traffic metrics (SSE) | Admin-2, Admin-3 |
| `/monitoring/system/health` | GET | System health metrics | Admin-2, Admin-3 |

## Configuration

### Environment Variables

```bash
# Service Discovery
SERVICE_DISCOVERY=ENV  # or CONSUL, ETCD
CONSUL_HOST=consul:8500
ETCD_HOST=etcd:2379

# Dashboard URLs (fallback if service discovery not used)
GRAFANA_URL=http://grafana:3000
OFFER_MANAGEMENT_URL=http://offer-management:8000
VEHICLE_CONFIG_URL=http://vehicle-config:8000

# JWT
JWT_SECRET=your-secret-key

# MinIO
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
```

## Usage Examples

### Dynamic Swagger Access

```bash
# Get Swagger UI with role-based navigation
curl -H "Authorization: Bearer <JWT_TOKEN>" http://gateway:8000/docs
```

### Document Validation

```python
# Get pre-signed URL for document
response = await client.get(
    "/documents/doc-123/url",
    headers={"Authorization": f"Bearer {token}"}
)
url = response.json()["url"]  # Valid for 10 minutes

# Process validation
response = await client.post(
    "/verify/process",
    params={
        "document_id": "doc-123",
        "status": "request_info",
        "notes": "Please provide additional ID proof"
    },
    headers={"Authorization": f"Bearer {token}"}
)
```

### Live Traffic Monitoring

```javascript
// Connect to SSE stream
const eventSource = new EventSource(
    '/monitoring/live/traffic?query=rate(maps_ride_requests_total[5m])&interval=2'
);

eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    updateDashboard(data);
};
```

### Grafana SSO Proxy

```bash
# Access Grafana via SSO proxy
curl -H "Authorization: Bearer <JWT_TOKEN>" \
     http://gateway:8000/grafana/api/dashboards/home
```

## Performance Characteristics

| Feature | Data Delivery | Performance Impact | Admin Access |
|---------|---------------|-------------------|--------------|
| Geo-Drilldown | Prometheus Scrape (15s) | Low (Scrape-based) | Admin 2, 3 |
| Offers/Commission | WebSocket (Real-time) | Medium (Active Socket) | Admin 3 |
| Doc Validation | Server-Sent Events (SSE) | Low (Passive Stream) | Admin 1, 3 |
| Auth/SSO | JWT / Redis Session | Negligible | All Admins |

## Best Practices

1. **Service Discovery**: Use Consul/Etcd in production for dynamic service resolution
2. **Caching**: Swagger UI template cached, but links remain dynamic
3. **Debouncing**: All SSE streams debounced to 2 seconds
4. **Pre-signed URLs**: MinIO URLs expire in 10 minutes (lazy-loading)
5. **Background Tasks**: Notifications sent asynchronously to keep UI responsive
6. **RBAC**: Always verify role before granting access

## Troubleshooting

### Service Discovery Not Working

1. Check `SERVICE_DISCOVERY` environment variable
2. Verify Consul/Etcd connectivity
3. Check fallback to environment variables

### Swagger Not Showing Navigation

1. Verify JWT token includes `role` claim
2. Check role is one of: `admin-1`, `admin-2`, `admin-3`
3. Verify dashboard URLs are configured

### SSE Stream Disconnecting

1. Check client supports Server-Sent Events
2. Verify network doesn't timeout (SSE requires keep-alive)
3. Check server logs for errors

### Grafana Proxy 403

1. Verify JWT token is valid
2. Check role has Grafana access (Admin-2 or Admin-3)
3. Verify Grafana URL is correct

## References

- [FastAPI Server-Sent Events](https://fastapi.tiangolo.com/advanced/server-sent-events/)
- [Prometheus Query API](https://prometheus.io/docs/prometheus/latest/querying/api/)
- [Grafana Live API](https://grafana.com/docs/grafana/latest/live/live-api/)
- [MinIO Pre-signed URLs](https://min.io/docs/minio/linux/developers/python/API.html#presigned-get-object)

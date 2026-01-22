# Agent Configuration Summary

## Overview

This document summarizes the configuration of all agents in the Navigate monorepo, including the newly added agents: bid-calibration, reputation, automation-testing, and monitoring.

## Exposed ports & URLs (developer quick reference)

The following host ports are exposed by `docker-compose.yml`:

| Service | Host Port | Container Port | URL | Notes |
|---|---:|---:|---|---|
| Gateway | 8080 | 8000 | http://localhost:8080 | Main external entry point + Swagger |
| Treasurer | 8002 | 8000 | http://localhost:8002 | Direct access (includes Titanium endpoints) |
| Offer Management | 8003 | 8000 | http://localhost:8003 | Direct access |
| Redis | 6379 | 6379 | redis://localhost:6379 | Password-protected |
| Postgres (PostGIS) | 5432 | 5432 | postgresql://localhost:5432 | `navigate-postgres` |
| MinIO API | 9000 | 9000 | http://localhost:9000 | Object storage |
| MinIO Console | 9001 | 9001 | http://localhost:9001 | Admin console |

Monitoring stack (separate compose file) exposes:

| Service | Host Port | URL |
|---|---:|---|
| Prometheus | 9090 | http://localhost:9090 |
| Grafana | 3000 | http://localhost:3000 |

## Docker Compose Configuration

### Newly Configured Agents

#### 1. Bid Calibration Agent
- **Container**: `navigate-bid-calibration`
- **Service Name**: `bid-calibration`
- **Dependencies**: Redis, Matchmaker
- **Network**: Maps-network
- **Port**: 8000 (internal)

#### 2. Reputation Agent
- **Container**: `navigate-reputation`
- **Service Name**: `reputation`
- **Dependencies**: Redis
- **Network**: Maps-network
- **Port**: 8000 (internal)

#### 3. Automation Testing Agent
- **Container**: `navigate-automation-testing`
- **Service Name**: `automation-testing`
- **Dependencies**: Redis, Gateway, Matchmaker
- **Network**: Maps-network
- **Port**: 8000 (internal)
- **Environment Variables**:
  - `GATEWAY_URL=http://gateway:8000`
  - `MATCHMAKER_URL=http://matchmaker:8000`
  - `REGISTRATION_PASSENGER_URL=http://registration-passenger:8000`
  - `REGISTRATION_DRIVER_URL=http://registration-driver:8000`
  - `BID_CALIBRATION_URL=http://bid-calibration:8000`
  - `TREASURER_URL=http://treasurer:8000`
  - `CANCELLATION_URL=http://cancellation:8000`
  - `COMPLIANCE_AUDIT_URL=http://compliance-audit:8000`
  - `ARCHIVIST_URL=http://archivist:8000`
  - `SUPERVISOR_URL=http://supervisor:8000`

#### 4. Monitoring Agent
- **Container**: `navigate-monitoring`
- **Service Name**: `monitoring`
- **Dependencies**: Redis, Supervisor
- **Network**: Maps-network
- **Port**: 8000 (internal)
- **Environment Variables**:
  - `SUPERVISOR_URL=http://supervisor:8000`

#### 5. Subscription Agent (Added)
- **Container**: `navigate-subscription`
- **Service Name**: `subscription`
- **Dependencies**: Redis
- **Network**: Maps-network
- **Port**: 8000 (internal)

## Prometheus Configuration

### Scrape Targets Added

All new agents are configured in `prometheus/prometheus.yml`:

```yaml
# Bid Calibration Agent
- job_name: 'bid-calibration'
  static_configs:
    - targets: ['bid-calibration:8000']
      labels:
        agent: 'bid-calibration'
        service: 'pricing'

# Reputation Agent
- job_name: 'reputation'
  static_configs:
    - targets: ['reputation:8000']
      labels:
        agent: 'reputation'
        service: 'gamification'

# Automation Testing Agent
- job_name: 'automation-testing'
  static_configs:
    - targets: ['automation-testing:8000']
      labels:
        agent: 'automation-testing'
        service: 'testing'

# Monitoring Agent
- job_name: 'monitoring'
  static_configs:
    - targets: ['monitoring:8000']
      labels:
        agent: 'monitoring'
        service: 'monitoring'
```

### Scrape Configuration

- **Interval**: 15 seconds
- **Evaluation Interval**: 15 seconds
- **Retention**: 30 days
- **All agents expose metrics at**: `/metrics`

## Grafana Configuration

### Network Configuration

The monitoring stack (Prometheus + Grafana) uses the same network as the main services:

- **Network**: `Maps-network` (external, shared with main docker-compose)
- **Prometheus**: `http://prometheus:9090` (internal)
- **Grafana**: `http://localhost:3000` (external access)

### Datasource

Prometheus datasource is automatically provisioned:
- **Name**: Prometheus
- **URL**: `http://prometheus:9090`
- **Type**: Prometheus
- **Default**: Yes

### Dashboards

Dashboards are automatically provisioned from:
- `grafana/provisioning/dashboards/`

## Service Dependencies

### Dependency Graph

```
Redis (Core)
├── Matchmaker
│   └── Bid Calibration
├── Gateway
│   └── Automation Testing
├── Supervisor
│   └── Monitoring
├── Reputation (standalone)
└── Subscription (standalone)
```

## Health Checks

All agents expose health check endpoints:

- **Health**: `GET /health`
- **Readiness**: `GET /health/ready`
- **Metrics**: `GET /metrics`

## Network Configuration

### Main Services Network
- **Name**: `Maps-network`
- **Driver**: `bridge`
- **Used by**: All main application services

### Monitoring Stack Network
- **Name**: `Maps-network` (external, shared)
- **Used by**: Prometheus, Grafana

## Environment Variables

### Common Variables
- `REDIS_HOST`: Maps-redis
- `REDIS_PORT`: 6379
- `REDIS_USERNAME`: gateway (or service-specific)
- `REDIS_PASSWORD`: gateway_psk_2024!secure
- `SERVICE_NAME`: Agent-specific service name
- `LOG_LEVEL`: INFO
- `NAVIGATE_PSK`: Default PSK (change in production)

### Postgres (Treasurer Titanium)

Treasurer reads a `DATABASE_URL` for Postgres access:

- `DATABASE_URL=postgresql://${POSTGRES_USER:-navigate}:${POSTGRES_PASSWORD:-navigate}@postgres:5432/${POSTGRES_DB:-navigate}`

Dev/prod toggles relevant to Titanium:

- `ALLOW_DEV_AUTH_BYPASS` (Treasurer): must be **false** in production.
- `TREASURER_CORS_ORIGINS` (Treasurer): comma-separated allowlist (empty by default).

### Agent-Specific Variables

#### Bid Calibration
- No additional variables

#### Reputation
- No additional variables

#### Automation Testing
- `GATEWAY_URL`: http://gateway:8000
- `MATCHMAKER_URL`: http://matchmaker:8000
- `REGISTRATION_PASSENGER_URL`: http://registration-passenger:8000
- `REGISTRATION_DRIVER_URL`: http://registration-driver:8000
- `BID_CALIBRATION_URL`: http://bid-calibration:8000
- `TREASURER_URL`: http://treasurer:8000
- `CANCELLATION_URL`: http://cancellation:8000
- `COMPLIANCE_AUDIT_URL`: http://compliance-audit:8000
- `ARCHIVIST_URL`: http://archivist:8000
- `SUPERVISOR_URL`: http://supervisor:8000

#### Monitoring
- `SUPERVISOR_URL`: http://supervisor:8000

## Starting Services

### Start Main Services
```bash
docker-compose up -d
```

### Start Monitoring Stack
```bash
docker-compose -f docker-compose.monitoring.yml up -d
```

### Start All Services
```bash
docker-compose up -d
docker-compose -f docker-compose.monitoring.yml up -d
```

## Verification

### Check Agent Health
```bash
# Check all agents
docker-compose ps

# Check specific agent logs
docker-compose logs -f bid-calibration
docker-compose logs -f reputation
docker-compose logs -f automation-testing
docker-compose logs -f monitoring
```

### Verify Prometheus Scraping
1. Open Prometheus: http://localhost:9090
2. Go to Status → Targets
3. Verify all agents show as "UP"

### Verify Grafana
1. Open Grafana: http://localhost:3000
2. Login: admin/admin
3. Check Dashboards → Navigate
4. Verify all agents appear in dropdowns

## Metrics Endpoints

All agents expose metrics at `/metrics`:

- Bid Calibration: http://bid-calibration:8000/metrics
- Reputation: http://reputation:8000/metrics
- Automation Testing: http://automation-testing:8000/metrics
- Monitoring: http://monitoring:8000/metrics

## Troubleshooting

### Agent Not Starting
1. Check logs: `docker-compose logs <agent-name>`
2. Verify Redis is healthy: `docker-compose ps redis`
3. Check network connectivity: `docker network inspect navigate-monorepo_Maps-network`

### Prometheus Not Scraping
1. Verify agent is running: `docker-compose ps`
2. Check Prometheus targets: http://localhost:9090/targets
3. Verify network connectivity between Prometheus and agents

### Grafana Not Loading Dashboards
1. Check Grafana logs: `docker-compose -f docker-compose.monitoring.yml logs grafana`
2. Verify Prometheus datasource: Grafana → Configuration → Data Sources
3. Check dashboard provisioning: `grafana/provisioning/dashboards/`

## Next Steps

1. **Custom Dashboards**: Create Grafana dashboards for new agents
2. **Alerts**: Configure Prometheus alerts for new agents
3. **Service Discovery**: Consider using Prometheus service discovery for dynamic agent discovery
4. **Metrics**: Add custom metrics specific to each agent's functionality

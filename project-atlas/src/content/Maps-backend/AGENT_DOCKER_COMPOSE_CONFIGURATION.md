# Agent Docker Compose & Monitoring Configuration Guide

## Overview

This document provides the exact configuration needed to add the new agents (bid-calibration, reputation, automation-testing, monitoring) to docker-compose.yml, Prometheus, and Grafana.

## ✅ Completed Configurations

### 1. Prometheus Configuration

**File**: `prometheus/prometheus.yml`

The following scrape targets have been added:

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

### 2. Docker Compose Monitoring Network

**File**: `docker-compose.monitoring.yml`

Updated to use `Maps-network` (external) to connect with main services:

```yaml
networks:
  Maps-network:
    external: true
```

## 📝 Required Docker Compose Changes

**File**: `docker-compose.yml`

Add the following services **before the `volumes:` section** (after line 317):

```yaml
  subscription:
    build:
      context: .
      dockerfile: agents/subscription/Dockerfile
    container_name: navigate-subscription
    env_file:
      - .env
    environment:
      - REDIS_HOST=${REDIS_HOST:-Maps-redis}
      - REDIS_PORT=${REDIS_PORT:-6379}
      - REDIS_USERNAME=${REDIS_USERNAME:-gateway}
      - REDIS_PASSWORD=${REDIS_PASSWORD:-gateway_psk_2024!secure}
      - SERVICE_NAME=subscription
      - LOG_LEVEL=${LOG_LEVEL:-INFO}
      - REPO_TYPE=${REPO_TYPE:-REDIS}
    depends_on:
      redis:
        condition: service_healthy
    networks:
      - Maps-network
    restart: unless-stopped

  bid-calibration:
    build:
      context: .
      dockerfile: agents/bid-calibration/Dockerfile
    container_name: navigate-bid-calibration
    env_file:
      - .env
    environment:
      - REDIS_HOST=${REDIS_HOST:-Maps-redis}
      - REDIS_PORT=${REDIS_PORT:-6379}
      - REDIS_USERNAME=${REDIS_USERNAME:-gateway}
      - REDIS_PASSWORD=${REDIS_PASSWORD:-gateway_psk_2024!secure}
      - SERVICE_NAME=bid-calibration
      - LOG_LEVEL=${LOG_LEVEL:-INFO}
      - NAVIGATE_PSK=${NAVIGATE_PSK:-default_psk_change_in_production}
    depends_on:
      redis:
        condition: service_healthy
      matchmaker:
        condition: service_started
    networks:
      - Maps-network
    restart: unless-stopped

  reputation:
    build:
      context: .
      dockerfile: agents/reputation/Dockerfile
    container_name: navigate-reputation
    env_file:
      - .env
    environment:
      - REDIS_HOST=${REDIS_HOST:-Maps-redis}
      - REDIS_PORT=${REDIS_PORT:-6379}
      - REDIS_USERNAME=${REDIS_USERNAME:-gateway}
      - REDIS_PASSWORD=${REDIS_PASSWORD:-gateway_psk_2024!secure}
      - SERVICE_NAME=reputation
      - LOG_LEVEL=${LOG_LEVEL:-INFO}
      - NAVIGATE_PSK=${NAVIGATE_PSK:-default_psk_change_in_production}
    depends_on:
      redis:
        condition: service_healthy
    networks:
      - Maps-network
    restart: unless-stopped

  automation-testing:
    build:
      context: .
      dockerfile: agents/automation-testing/Dockerfile
    container_name: navigate-automation-testing
    env_file:
      - .env
    environment:
      - REDIS_HOST=${REDIS_HOST:-Maps-redis}
      - REDIS_PORT=${REDIS_PORT:-6379}
      - REDIS_USERNAME=${REDIS_USERNAME:-gateway}
      - REDIS_PASSWORD=${REDIS_PASSWORD:-gateway_psk_2024!secure}
      - SERVICE_NAME=automation-testing
      - LOG_LEVEL=${LOG_LEVEL:-INFO}
      - GATEWAY_URL=http://gateway:8000
      - MATCHMAKER_URL=http://matchmaker:8000
      - REGISTRATION_PASSENGER_URL=http://registration-passenger:8000
      - REGISTRATION_DRIVER_URL=http://registration-driver:8000
      - BID_CALIBRATION_URL=http://bid-calibration:8000
      - TREASURER_URL=http://treasurer:8000
      - CANCELLATION_URL=http://cancellation:8000
      - COMPLIANCE_AUDIT_URL=http://compliance-audit:8000
      - ARCHIVIST_URL=http://archivist:8000
      - SUPERVISOR_URL=http://supervisor:8000
    depends_on:
      redis:
        condition: service_healthy
      gateway:
        condition: service_started
      matchmaker:
        condition: service_started
    networks:
      - Maps-network
    restart: unless-stopped

  monitoring:
    build:
      context: .
      dockerfile: agents/monitoring/Dockerfile
    container_name: navigate-monitoring
    env_file:
      - .env
    environment:
      - REDIS_HOST=${REDIS_HOST:-Maps-redis}
      - REDIS_PORT=${REDIS_PORT:-6379}
      - REDIS_USERNAME=${REDIS_USERNAME:-gateway}
      - REDIS_PASSWORD=${REDIS_PASSWORD:-gateway_psk_2024!secure}
      - SERVICE_NAME=monitoring
      - LOG_LEVEL=${LOG_LEVEL:-INFO}
      - NAVIGATE_PSK=${NAVIGATE_PSK:-default_psk_change_in_production}
      - SUPERVISOR_URL=http://supervisor:8000
    depends_on:
      redis:
        condition: service_healthy
      supervisor:
        condition: service_started
    networks:
      - Maps-network
    restart: unless-stopped
```

## 🔧 Manual Steps Required

### Step 1: Update docker-compose.yml

1. Open `docker-compose.yml`
2. Find the line `restart: unless-stopped` after the `promotions` service (around line 317)
3. Add the services above **before** the `volumes:` section
4. Save the file

### Step 2: Verify Prometheus Configuration

The Prometheus configuration has been updated. Verify by checking:

```bash
# Check Prometheus config
cat prometheus/prometheus.yml | grep -A 5 "bid-calibration\|reputation\|automation-testing\|monitoring"
```

### Step 3: Update Monitoring Network

The `docker-compose.monitoring.yml` has been updated to use `Maps-network` as external. Verify:

```yaml
networks:
  Maps-network:
    external: true
```

### Step 4: Start Services

```bash
# Start main services (creates Maps-network)
docker-compose up -d

# Start monitoring stack (uses existing Maps-network)
docker-compose -f docker-compose.monitoring.yml up -d
```

## ✅ Verification Checklist

### Docker Compose
- [ ] All 4 new agents added to `docker-compose.yml`
- [ ] Subscription agent added (if not already present)
- [ ] All agents use `Maps-network`
- [ ] Dependencies correctly configured

### Prometheus
- [ ] 4 new scrape targets added
- [ ] All targets use port 8000
- [ ] Labels correctly set (agent, service)

### Network
- [ ] `docker-compose.monitoring.yml` uses `Maps-network` as external
- [ ] Prometheus and Grafana can reach all agents

### Health Checks
- [ ] All agents expose `/health` and `/health/ready`
- [ ] All agents expose `/metrics` for Prometheus

## 📊 Monitoring Integration

### Prometheus Targets

After starting services, verify targets in Prometheus:
1. Open: http://localhost:9090
2. Navigate to: Status → Targets
3. Verify all agents show as "UP"

### Grafana Dashboards

Grafana will automatically discover the new agents:
1. Open: http://localhost:3000
2. Login: admin/admin
3. Navigate to: Dashboards → Navigate
4. New agents should appear in dropdowns

### Metrics Endpoints

All agents expose metrics at:
- Bid Calibration: http://bid-calibration:8000/metrics
- Reputation: http://reputation:8000/metrics
- Automation Testing: http://automation-testing:8000/metrics
- Monitoring: http://monitoring:8000/metrics

## 🔍 Troubleshooting

### Agents Not Starting
```bash
# Check logs
docker-compose logs bid-calibration
docker-compose logs reputation
docker-compose logs automation-testing
docker-compose logs monitoring

# Check network
docker network inspect navigate-monorepo_Maps-network
```

### Prometheus Not Scraping
```bash
# Check Prometheus targets
curl http://localhost:9090/api/v1/targets

# Check agent metrics endpoint
curl http://bid-calibration:8000/metrics
```

### Network Issues
```bash
# Verify network exists
docker network ls | grep Maps-network

# Recreate network if needed
docker network create Maps-network
```

## 📝 Summary

### Configuration Status

| Component | Status | Notes |
|-----------|--------|-------|
| Prometheus Config | ✅ Complete | All 4 agents added |
| Monitoring Network | ✅ Complete | Uses Maps-network external |
| Docker Compose | ⚠️ Manual | Add services before volumes section |
| Grafana | ✅ Auto | Will discover new agents automatically |

### Next Steps

1. **Add services to docker-compose.yml** (manual step required)
2. **Start services**: `docker-compose up -d`
3. **Start monitoring**: `docker-compose -f docker-compose.monitoring.yml up -d`
4. **Verify in Prometheus**: http://localhost:9090/targets
5. **Verify in Grafana**: http://localhost:3000

All configurations are ready. The only remaining step is to manually add the services to `docker-compose.yml` as shown above.

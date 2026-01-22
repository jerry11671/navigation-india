# Monitoring Agent - Standalone Health Monitoring

## Overview

The Monitoring Agent is a standalone service that provides real-time health monitoring and anomaly detection for the Navigate monorepo. It is completely isolated from core booking services (Matchmaker, Treasurer) and operates in read-only mode.

## Architecture

### Isolation & Independence

- **Read-Only Access**: Only reads from Redis/Postgres, never writes
- **Logical Separation**: Completely isolated from Matchmaker and Treasurer
- **Crash Resilience**: If Monitoring Agent crashes, core services continue unaffected
- **No Performance Impact**: Uses Prometheus metrics (passive monitoring) instead of direct database queries

### Key Features

1. **Health Polling**: Polls `/health/ready` endpoints every 10 seconds
2. **Anomaly Detection**: Detects silent failures, latency spikes, memory thresholds
3. **Supervisor Reporting**: Sends structured status packets to Supervisor
4. **Prometheus Integration**: Uses Prometheus metrics for passive monitoring

## Components

### 1. Health Monitor Loop

Polls all agents' `/health/ready` endpoints every 10 seconds:

```python
# Checks agents concurrently
- Gateway
- Matchmaker
- Treasurer
- Archivist
- Subscription
- Cancellation
- Strategist
- Supervisor
```

**Output:**
- Agent availability (UP/DOWN count)
- Response times
- Status tracking

### 2. Anomaly Detection

Detects various anomalies:

#### Silent Failures
- **Trigger**: 0 rides booked in major city for 5 minutes
- **Detection**: Uses Prometheus metrics (`maps_ride_requests_total`)
- **Action**: Triggers Supervisor Alert for Admin-3 notification

#### Latency Spikes
- **Trigger**: P99 latency > 2 seconds
- **Detection**: Prometheus query (`histogram_quantile(0.99, ...)`)
- **Output**: List of cities with latency spikes

#### Redis Memory Threshold
- **Trigger**: Redis memory usage > 90%
- **Detection**: Redis INFO command (read-only)
- **Action**: Alert Supervisor

#### Agent Down
- **Trigger**: Agent health check fails
- **Detection**: Health polling results
- **Action**: Immediate alert

### 3. Supervisor Communication

Sends structured `SystemStatusPacket` to Supervisor every 10 seconds:

```json
{
  "timestamp": "2024-01-15T10:00:00Z",
  "agent_availability": {
    "matchmaker": "up",
    "treasurer": "down",
    ...
  },
  "up_count": 7,
  "down_count": 1,
  "p99_latency_spikes": [
    {
      "city": "San Francisco",
      "latency": 2.5,
      "threshold": 2.0
    }
  ],
  "redis_memory_status": {
    "used": 1000000000,
    "total": 2000000000,
    "percentage": 0.5,
    "threshold_exceeded": false
  },
  "anomalies": [
    {
      "type": "silent_failure",
      "city": "Los Angeles",
      "duration_seconds": 350,
      "message": "No rides booked in Los Angeles for 5.8 minutes"
    }
  ]
}
```

## Configuration

### Environment Variables

```bash
# Service Discovery
SERVICE_DISCOVERY=ENV  # or CONSUL, ETCD

# Supervisor Endpoint
SUPERVISOR_ENDPOINT=http://supervisor:8000

# Health Check Interval (seconds)
HEALTH_CHECK_INTERVAL=10

# Anomaly Thresholds
SILENT_FAILURE_THRESHOLD=300  # 5 minutes
LATENCY_SPIKE_THRESHOLD=2.0  # seconds
REDIS_MEMORY_THRESHOLD=0.9  # 90%
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/health/ready` | GET | Readiness check |
| `/status` | GET | Current monitoring status |

## Supervisor Integration

The Supervisor Agent receives status packets via:

```
POST /monitoring/status
```

The Supervisor processes:
- Agent availability updates
- Anomaly alerts
- Triggers Admin-3 notifications via Command Center
- Decides on traffic re-routing

## Anomaly Types

### Silent Failure

**Detection:**
- Query Prometheus: `sum(rate(maps_ride_requests_total{status="BOOKED"}[5m])) by (city)`
- Check if major city has 0 rides for 5+ minutes

**Action:**
- Log CRITICAL alert
- Send to Supervisor
- Supervisor triggers Admin-3 notification
- Supervisor may decide to re-route traffic

### Latency Spike

**Detection:**
- Query Prometheus: `histogram_quantile(0.99, rate(navigate_request_duration_seconds_bucket[5m]))`
- Check if P99 > threshold (2 seconds)

**Action:**
- Log WARNING
- Include in status packet
- Supervisor may trigger scaling

### Redis Memory Threshold

**Detection:**
- Redis INFO command (read-only)
- Check if memory usage > 90%

**Action:**
- Log WARNING
- Alert Supervisor
- May trigger Redis cleanup or scaling

### Agent Down

**Detection:**
- Health check fails (timeout or non-200 response)

**Action:**
- Immediate alert
- Supervisor may trigger restart or failover

## Resource Efficiency

### Passive Monitoring

- **No Database Queries**: Uses Prometheus metrics only
- **Read-Only Operations**: Only reads from Redis (INFO command)
- **No Performance Impact**: All operations are non-blocking
- **Efficient Polling**: 10-second intervals (configurable)

### Isolation

- **Separate Process**: Runs in its own container
- **No Shared State**: Doesn't share memory with other agents
- **Independent Failure**: Crashes don't affect core services

## Deployment

### Docker

```bash
docker build -t navigate-monitoring -f agents/monitoring/Dockerfile .
docker run -d \
  --name monitoring \
  --network navigate-network \
  -e SERVICE_DISCOVERY=ENV \
  -e SUPERVISOR_ENDPOINT=http://supervisor:8000 \
  navigate-monitoring
```

### Docker Compose

```yaml
monitoring:
  build:
    context: .
    dockerfile: agents/monitoring/Dockerfile
  container_name: navigate-monitoring
  networks:
    - navigate-network
  environment:
    - SERVICE_DISCOVERY=ENV
    - SUPERVISOR_ENDPOINT=http://supervisor:8000
  depends_on:
    - supervisor
```

## Monitoring the Monitor

The Monitoring Agent itself is monitored by:
- Supervisor Agent (health checks)
- Prometheus (metrics exposed at `/metrics`)
- Grafana (dashboards)

## Best Practices

1. **Read-Only Access**: Never write to production databases
2. **Error Handling**: All operations wrapped in try/except
3. **Graceful Degradation**: Continues monitoring even if Supervisor is down
4. **Resource Limits**: Set CPU/memory limits in production
5. **Logging**: Comprehensive logging for debugging

## Troubleshooting

### Monitoring Agent Not Reporting

1. Check Supervisor endpoint is accessible
2. Verify service discovery is working
3. Check logs for connection errors

### False Positive Anomalies

1. Adjust thresholds in configuration
2. Verify Prometheus metrics are accurate
3. Check time windows for silent failures

### High Resource Usage

1. Increase polling intervals
2. Reduce number of agents monitored
3. Optimize Prometheus queries

## References

- [Supervisor Agent](../agents/supervisor/main.py)
- [Prometheus Metrics](../shared/metrics.py)
- [Service Discovery](../shared/service_discovery.py)

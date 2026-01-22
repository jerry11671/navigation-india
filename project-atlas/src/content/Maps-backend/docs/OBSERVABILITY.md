# Navigate Monorepo - Observability Guide

## Overview

The Navigate monorepo uses **Prometheus** for metrics collection and **Grafana** for visualization. All agents are instrumented with standardized metrics for comprehensive observability.

## Architecture

### Metrics Collection

- **Prometheus**: Scrapes metrics from all agents via `/metrics` endpoints
- **Grafana**: Visualizes metrics with pre-configured dashboards
- **MetricsFactory**: Centralized factory for initializing metrics without process-state conflicts

### Metrics Exposed

#### HTTP Metrics
- `navigate_http_requests_total`: Total HTTP requests (labels: agent_name, endpoint, method, status_code)
- `navigate_request_duration_seconds`: Request duration histogram (labels: agent_name, endpoint, method)

#### Agent Health
- `navigate_agent_heartbeat`: Agent liveness (0 = down, 1 = up) (labels: agent_name, instance_id)

#### Business Metrics
- `navigate_bau_success_rate`: BAU task success/failure counter (labels: agent_name, task_type, status)
- `navigate_ride_requests_total`: Ride requests counter (labels: agent_name, status)
- `navigate_bids_total`: Bids counter (labels: agent_name, status)
- `navigate_cancellations_total`: Cancellations counter (labels: agent_name, actor, reason_code)
- `navigate_subscriptions_total`: Subscriptions counter (labels: agent_name, tier, status)
- `navigate_feature_usage_total`: Feature usage counter (labels: agent_name, feature_name, tier)

#### System Metrics
- `navigate_errors_total`: Error counter (labels: agent_name, error_type, error_code)
- `navigate_queue_size`: Queue size gauge (labels: agent_name, queue_name)
- `navigate_active_connections`: Active connections gauge (labels: agent_name, connection_type)

## Setup

### 1. Install Dependencies

Each agent requires `prometheus-client` and optionally `prometheus-fastapi-instrumentator`:

```bash
pip install prometheus-client prometheus-fastapi-instrumentator
```

### 2. Start Monitoring Stack

```bash
docker-compose -f docker-compose.monitoring.yml up -d
```

This starts:
- **Prometheus** on `http://localhost:9090`
- **Grafana** on `http://localhost:3000` (admin/admin)

### 3. Configure Prometheus

Prometheus is pre-configured to scrape all agents. Update `prometheus/prometheus.yml` if agent ports change.

### 4. Access Dashboards

1. Open Grafana: `http://localhost:3000`
2. Login with `admin/admin`
3. Navigate to **Dashboards** → **Navigate**
4. Available dashboards:
   - **Navigate - System Overview**: System-wide metrics
   - **Navigate - Agent Detail View**: Per-agent metrics (select agent from dropdown)

## Agent Integration

### Automatic Integration

All agents automatically expose metrics via:

1. **FastAPI Instrumentator**: Zero-touch HTTP metrics via `prometheus-fastapi-instrumentator`
2. **Custom Middleware**: Additional metrics via `MetricsMiddleware`
3. **Metrics Endpoint**: `/metrics` endpoint on all agents

### Manual Metrics Recording

Agents can record custom metrics:

```python
from shared.metrics import MetricsFactory

# Record BAU task success/failure
MetricsFactory.record_bau_task("matchmaker", "bid_accept", success=True)

# Record error
MetricsFactory.record_error("matchmaker", "validation", "INVALID_RIDE")

# Update queue size
MetricsFactory.set_queue_size("matchmaker", "payment_queue", size=42)

# Update active connections
MetricsFactory.set_active_connections("matchmaker", "redis", count=5)
```

## Multi-Process Support

For Gunicorn multi-worker setups, set the `PROMETHEUS_MULTIPROC_DIR` environment variable:

```bash
export PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus_multiproc_dir
```

The `MetricsFactory` automatically detects multi-process mode and uses `MultiProcessCollector`.

## Grafana Dashboards

### System Overview Dashboard

- **Agent Heartbeat**: Real-time agent liveness
- **HTTP Requests Rate**: Request rate per agent/endpoint
- **Request Duration (p95)**: 95th percentile latency
- **BAU Success Rate**: Business task success rate
- **Error Rate**: Error rate by type
- **Queue Sizes**: Queue depth monitoring
- **Active Connections**: Connection pool monitoring
- **Business Metrics**: Ride requests, bids, etc.

### Agent Detail Dashboard

- **Agent Status**: Per-instance liveness
- **Request Rate**: Per-endpoint request rate
- **Request Duration**: p50, p95, p99 latencies
- **BAU Task Success Rate**: Per-task-type success rate
- **Error Rate**: Per-error-type error rate
- **Queue Sizes**: Per-queue monitoring

## Alerting (Future)

Recommended alerts:

1. **Agent Down**: `navigate_agent_heartbeat == 0` for > 1 minute
2. **High Error Rate**: `rate(navigate_errors_total[5m]) > 10` for > 5 minutes
3. **High Latency**: `histogram_quantile(0.95, navigate_request_duration_seconds) > 2` for > 5 minutes
4. **BAU Failure Rate**: `rate(navigate_bau_success_rate{status="failure"}[5m]) / rate(navigate_bau_success_rate[5m]) > 0.1` for > 5 minutes
5. **Queue Backlog**: `navigate_queue_size > 1000` for > 10 minutes

## Troubleshooting

### Metrics Not Appearing

1. Check agent `/metrics` endpoint: `curl http://localhost:8000/metrics`
2. Verify Prometheus is scraping: Check `http://localhost:9090/targets`
3. Check Grafana datasource: Verify Prometheus connection in Grafana

### Multi-Process Issues

1. Ensure `PROMETHEUS_MULTIPROC_DIR` is set
2. Ensure directory is writable by all workers
3. Restart workers after setting environment variable

### High Cardinality

If metrics have too many unique label combinations:
1. Review label usage in `shared/metrics.py`
2. Consider reducing label dimensions
3. Use recording rules in Prometheus to aggregate

## Best Practices

1. **Use Standard Metrics**: Prefer using metrics from `shared/metrics.py` over creating new ones
2. **Label Carefully**: Avoid high-cardinality labels (e.g., user IDs)
3. **Record BAU Tasks**: Always record BAU task success/failure for critical operations
4. **Update Heartbeat**: Ensure heartbeat is updated on startup/shutdown
5. **Monitor Dashboards**: Regularly review dashboards for anomalies

## References

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [prometheus-client Python](https://github.com/prometheus/client_python)
- [prometheus-fastapi-instrumentator](https://github.com/trallnag/prometheus-fastapi-instrumentator)

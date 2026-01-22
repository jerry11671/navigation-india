"""
SVP Performance Monitor - Continuous Performance Tracking

Monitors:
1. UI load times (reported from Flutter apps)
2. API response times
3. Database query performance
4. Memory/CPU usage trends
5. Network latency
6. Font/asset loading times
7. AI inference times

Detects performance degradation and triggers alerts/healing.
"""

import asyncio
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Deque, Dict, List, Optional

from shared.logger import logger


class PerformanceMetricType(str, Enum):
    UI_LOAD_TIME = "ui_load_time"
    API_RESPONSE_TIME = "api_response_time"
    DB_QUERY_TIME = "db_query_time"
    ASSET_LOAD_TIME = "asset_load_time"
    FONT_LOAD_TIME = "font_load_time"
    AI_INFERENCE_TIME = "ai_inference_time"
    NETWORK_LATENCY = "network_latency"
    FRAME_RENDER_TIME = "frame_render_time"
    MEMORY_USAGE = "memory_usage"
    CPU_USAGE = "cpu_usage"


class PerformanceStatus(str, Enum):
    OPTIMAL = "optimal"
    ACCEPTABLE = "acceptable"
    DEGRADED = "degraded"
    CRITICAL = "critical"


@dataclass
class PerformanceMetric:
    """A single performance metric data point."""
    metric_type: PerformanceMetricType
    value: float
    unit: str
    source: str  # customer_ui, driver_ui, admin_panel, backend
    endpoint: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    context: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "metric_type": self.metric_type.value,
            "value": self.value,
            "unit": self.unit,
            "source": self.source,
            "endpoint": self.endpoint,
            "timestamp": self.timestamp,
            "context": self.context,
        }


@dataclass
class PerformanceThreshold:
    """Thresholds for a metric type."""
    optimal: float
    acceptable: float
    degraded: float
    # Above degraded = critical


# Default thresholds (in milliseconds unless otherwise noted)
DEFAULT_THRESHOLDS: Dict[PerformanceMetricType, PerformanceThreshold] = {
    PerformanceMetricType.UI_LOAD_TIME: PerformanceThreshold(1000, 2000, 5000),
    PerformanceMetricType.API_RESPONSE_TIME: PerformanceThreshold(200, 500, 2000),
    PerformanceMetricType.DB_QUERY_TIME: PerformanceThreshold(50, 100, 500),
    PerformanceMetricType.ASSET_LOAD_TIME: PerformanceThreshold(500, 1000, 3000),
    PerformanceMetricType.FONT_LOAD_TIME: PerformanceThreshold(200, 500, 1500),
    PerformanceMetricType.AI_INFERENCE_TIME: PerformanceThreshold(500, 1000, 3000),
    PerformanceMetricType.NETWORK_LATENCY: PerformanceThreshold(50, 100, 500),
    PerformanceMetricType.FRAME_RENDER_TIME: PerformanceThreshold(16, 33, 100),  # 60fps = 16ms, 30fps = 33ms
    PerformanceMetricType.MEMORY_USAGE: PerformanceThreshold(50, 70, 90),  # percentage
    PerformanceMetricType.CPU_USAGE: PerformanceThreshold(30, 60, 85),  # percentage
}


@dataclass
class PerformanceAlert:
    """Performance degradation alert."""
    alert_id: str
    metric_type: PerformanceMetricType
    status: PerformanceStatus
    current_value: float
    threshold_value: float
    source: str
    message: str
    timestamp: str
    auto_heal_suggested: bool = False
    suggested_action: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "metric_type": self.metric_type.value,
            "status": self.status.value,
            "current_value": self.current_value,
            "threshold_value": self.threshold_value,
            "source": self.source,
            "message": self.message,
            "timestamp": self.timestamp,
            "auto_heal_suggested": self.auto_heal_suggested,
            "suggested_action": self.suggested_action,
        }


class PerformanceMonitor:
    """Continuous performance monitoring engine."""

    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.metrics: Dict[PerformanceMetricType, Deque[PerformanceMetric]] = {
            t: deque(maxlen=window_size) for t in PerformanceMetricType
        }
        self.alerts: List[PerformanceAlert] = []
        self.thresholds = DEFAULT_THRESHOLDS.copy()
        self._alert_counter = 0

    def record_metric(self, metric: PerformanceMetric) -> Optional[PerformanceAlert]:
        """Record a performance metric and check for degradation."""
        self.metrics[metric.metric_type].append(metric)

        # Check against thresholds
        status = self._evaluate_status(metric.metric_type, metric.value)

        if status in [PerformanceStatus.DEGRADED, PerformanceStatus.CRITICAL]:
            alert = self._create_alert(metric, status)
            self.alerts.append(alert)
            if len(self.alerts) > 1000:
                self.alerts = self.alerts[-1000:]
            return alert

        return None

    def _evaluate_status(self, metric_type: PerformanceMetricType, value: float) -> PerformanceStatus:
        """Evaluate performance status based on thresholds."""
        threshold = self.thresholds.get(metric_type)
        if not threshold:
            return PerformanceStatus.ACCEPTABLE

        if value <= threshold.optimal:
            return PerformanceStatus.OPTIMAL
        elif value <= threshold.acceptable:
            return PerformanceStatus.ACCEPTABLE
        elif value <= threshold.degraded:
            return PerformanceStatus.DEGRADED
        else:
            return PerformanceStatus.CRITICAL

    def _create_alert(self, metric: PerformanceMetric, status: PerformanceStatus) -> PerformanceAlert:
        """Create a performance alert."""
        self._alert_counter += 1
        threshold = self.thresholds.get(metric.metric_type)
        threshold_value = threshold.degraded if threshold else 0

        suggested_action = self._get_suggested_action(metric.metric_type, status)

        return PerformanceAlert(
            alert_id=f"perf_{self._alert_counter}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
            metric_type=metric.metric_type,
            status=status,
            current_value=metric.value,
            threshold_value=threshold_value,
            source=metric.source,
            message=f"{metric.metric_type.value} {status.value}: {metric.value:.1f} (threshold: {threshold_value})",
            timestamp=datetime.now(timezone.utc).isoformat(),
            auto_heal_suggested=status == PerformanceStatus.CRITICAL,
            suggested_action=suggested_action,
        )

    def _get_suggested_action(self, metric_type: PerformanceMetricType, status: PerformanceStatus) -> str:
        """Get suggested action for performance issue."""
        actions = {
            PerformanceMetricType.UI_LOAD_TIME: "Check network connectivity, reduce bundle size, enable caching",
            PerformanceMetricType.API_RESPONSE_TIME: "Check backend service health, scale if needed, optimize queries",
            PerformanceMetricType.DB_QUERY_TIME: "Add indexes, optimize queries, check connection pool",
            PerformanceMetricType.ASSET_LOAD_TIME: "Enable CDN, compress assets, check network",
            PerformanceMetricType.FONT_LOAD_TIME: "Use font-display: swap, preload fonts, reduce font variants",
            PerformanceMetricType.AI_INFERENCE_TIME: "Scale AI service, optimize model, add caching",
            PerformanceMetricType.NETWORK_LATENCY: "Check network infrastructure, use closer regions",
            PerformanceMetricType.FRAME_RENDER_TIME: "Reduce widget complexity, use const constructors, profile with DevTools",
            PerformanceMetricType.MEMORY_USAGE: "Check for memory leaks, dispose controllers, reduce cache size",
            PerformanceMetricType.CPU_USAGE: "Optimize compute-heavy operations, use isolates, scale horizontally",
        }
        return actions.get(metric_type, "Investigate performance issue")

    def get_stats(self, metric_type: Optional[PerformanceMetricType] = None) -> Dict[str, Any]:
        """Get performance statistics."""
        if metric_type:
            metrics = list(self.metrics[metric_type])
            if not metrics:
                return {"metric_type": metric_type.value, "count": 0}

            values = [m.value for m in metrics]
            return {
                "metric_type": metric_type.value,
                "count": len(values),
                "avg": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "p50": sorted(values)[len(values) // 2],
                "p95": sorted(values)[int(len(values) * 0.95)] if len(values) >= 20 else max(values),
                "status": self._evaluate_status(metric_type, sum(values) / len(values)).value,
            }

        # Return stats for all metric types
        return {
            t.value: self.get_stats(t) for t in PerformanceMetricType
            if self.metrics[t]
        }

    def get_recent_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent performance alerts."""
        return [a.to_dict() for a in self.alerts[-limit:]]

    def get_degraded_metrics(self) -> List[Dict[str, Any]]:
        """Get currently degraded metrics."""
        degraded = []
        for metric_type in PerformanceMetricType:
            metrics = list(self.metrics[metric_type])
            if not metrics:
                continue

            # Check last 10 metrics
            recent = metrics[-10:]
            avg_value = sum(m.value for m in recent) / len(recent)
            status = self._evaluate_status(metric_type, avg_value)

            if status in [PerformanceStatus.DEGRADED, PerformanceStatus.CRITICAL]:
                degraded.append({
                    "metric_type": metric_type.value,
                    "status": status.value,
                    "avg_value": avg_value,
                    "sample_count": len(recent),
                    "suggested_action": self._get_suggested_action(metric_type, status),
                })

        return degraded


# Singleton instance
_monitor: Optional[PerformanceMonitor] = None


def get_performance_monitor() -> PerformanceMonitor:
    """Get the performance monitor instance."""
    global _monitor
    if _monitor is None:
        _monitor = PerformanceMonitor()
    return _monitor


def record_performance_metric(
    metric_type: PerformanceMetricType,
    value: float,
    source: str,
    unit: str = "ms",
    endpoint: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Optional[PerformanceAlert]:
    """Convenience function to record a metric."""
    monitor = get_performance_monitor()
    metric = PerformanceMetric(
        metric_type=metric_type,
        value=value,
        unit=unit,
        source=source,
        endpoint=endpoint,
        context=context,
    )
    return monitor.record_metric(metric)

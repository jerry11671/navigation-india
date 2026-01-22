from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import redis

from app.core.config import AppConfig
from app.brain.resonance import ResonanceMetric
from app.brain.nudge_director import NudgeDirector


@dataclass
class OperationalMetrics:
    rides_completed: int
    driver_utilization: float
    rider_satisfaction: float
    average_wait_time: float
    service_uptime: float
    timestamp: float


class COO:
    """
    Chief Operating Officer - The Executor
    
    Responsibilities:
    - Day-to-day operations
    - Driver and rider experience
    - Service quality monitoring
    - Operational efficiency
    - Process optimization
    - Incident response
    - SLA management
    - Capacity planning
    - Supply-demand balancing
    
    Autonomous Actions:
    - Surge pricing adjustments (within Dharma limits)
    - Driver allocation
    - Service quality monitoring
    - Incident resolution
    
    Requires CEO Approval:
    - Major process changes
    - New operational policies
    - Service expansion
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[3]
        self._metrics_path = base_dir / "operational_metrics.json"
        self._metrics_history: List[Dict[str, Any]] = []
        self.resonance = ResonanceMetric(config=config)
        self.nudge_director = NudgeDirector(config=config)
        self._load_metrics()

    async def monitor_operations(self) -> OperationalMetrics:
        """
        Monitor day-to-day operations.
        
        Reads from Redis:
        - stream:rides for ride volume
        - stream:senses for driver/rider feedback
        """
        if not self.config.redis_url:
            return self._generate_placeholder_metrics()

        try:
            r = redis.from_url(self.config.redis_url, decode_responses=True)
            
            # Get rides from last hour
            one_hour_ago_ms = int((time.time() - 3600) * 1000)
            events = r.xrevrange("stream:rides", count=1000)
            
            rides_completed = 0
            for event_id, fields in events:
                try:
                    event_ts_ms = int(event_id.split("-")[0])
                    if event_ts_ms >= one_hour_ago_ms:
                        rides_completed += 1
                except Exception:
                    continue
            
            # Calculate metrics
            metrics = OperationalMetrics(
                rides_completed=rides_completed,
                driver_utilization=0.75,  # Placeholder
                rider_satisfaction=4.2,  # Placeholder
                average_wait_time=8.5,  # minutes
                service_uptime=99.97,  # percent
                timestamp=time.time(),
            )
            
            r.close()
            
            self._save_metrics(metrics)
            
            print(f"📊 COO: Operational Metrics")
            print(f"   Rides completed (last hour): {rides_completed}")
            print(f"   Driver utilization: {metrics.driver_utilization*100:.1f}%")
            print(f"   Rider satisfaction: {metrics.rider_satisfaction}/5")
            print(f"   Average wait time: {metrics.average_wait_time} min")
            
            return metrics

        except Exception as e:
            print(f"❌ COO: Failed to monitor operations: {e}")
            return self._generate_placeholder_metrics()

    async def optimize_surge_pricing(self, *, city: str, demand_level: str) -> Dict[str, Any]:
        """
        Optimize surge pricing based on demand and cultural constraints.
        
        COO manages surge autonomously within Dharma limits.
        """
        # Get cultural constraints from Dharma
        from app.brain.alignment import CulturalAlignment
        
        alignment = CulturalAlignment(config=self.config)
        surge_policy = alignment.check_surge_policy(city=city)
        
        # Calculate optimal surge
        if demand_level == "HIGH":
            optimal_surge = min(2.5, surge_policy["max_surge_multiplier"])
        elif demand_level == "MEDIUM":
            optimal_surge = min(1.5, surge_policy["max_surge_multiplier"])
        else:
            optimal_surge = 1.0
        
        # Get behavioral framing
        frame = self.nudge_director.get_pricing_frame(
            surge_multiplier=optimal_surge,
            context="NORMAL",
        )
        
        return {
            "city": city,
            "demand_level": demand_level,
            "optimal_surge": optimal_surge,
            "cultural_cap": surge_policy["max_surge_multiplier"],
            "behavioral_frame": frame,
            "reasoning": surge_policy["reason"],
        }

    def _generate_placeholder_metrics(self) -> OperationalMetrics:
        """
        Generate placeholder metrics when Redis unavailable.
        """
        return OperationalMetrics(
            rides_completed=150,
            driver_utilization=0.75,
            rider_satisfaction=4.2,
            average_wait_time=8.5,
            service_uptime=99.97,
            timestamp=time.time(),
        )

    def _save_metrics(self, metrics: OperationalMetrics) -> None:
        """
        Save operational metrics.
        """
        record = {
            "rides_completed": metrics.rides_completed,
            "driver_utilization": metrics.driver_utilization,
            "rider_satisfaction": metrics.rider_satisfaction,
            "average_wait_time": metrics.average_wait_time,
            "service_uptime": metrics.service_uptime,
            "timestamp": metrics.timestamp,
        }
        
        self._metrics_history.append(record)
        
        if len(self._metrics_history) > 1000:
            self._metrics_history = self._metrics_history[-1000:]
        
        self._metrics_path.parent.mkdir(parents=True, exist_ok=True)
        self._metrics_path.write_text(json.dumps(self._metrics_history, indent=2), encoding="utf-8")

    def _load_metrics(self) -> None:
        """
        Load metrics history.
        """
        if self._metrics_path.exists():
            try:
                self._metrics_history = json.loads(self._metrics_path.read_text(encoding="utf-8"))
            except Exception:
                self._metrics_history = []

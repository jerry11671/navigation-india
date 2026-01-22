"""
Incremental Aggregation System for Real-Time Metrics
O(1) updates instead of O(n) recalculation
"""

from decimal import Decimal
from typing import Dict, Any
import redis


class IncrementalAggregator:
    """
    Maintains running totals for O(1) metric queries
    
    Theory: Instead of scanning 10,000 rides each time,
    maintain running totals that update incrementally
    
    Complexity: O(1) per update, O(1) per query
    vs O(n) recalculation each time
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def increment_metric(
        self,
        metric_name: str,
        value: float,
        period: str = "daily",
    ):
        """
        Increment a metric incrementally
        
        Args:
            metric_name: e.g., "revenue", "rides", "costs"
            value: Amount to add
            period: "daily", "weekly", "monthly"
        """
        key = f"metrics:{period}:{metric_name}"
        
        # Increment (O(1) operation)
        self.redis.incrbyfloat(key, value)
        
        # Set TTL based on period
        ttl = {
            "daily": 86400 * 2,  # 2 days
            "weekly": 86400 * 14,  # 2 weeks
            "monthly": 86400 * 60,  # 2 months
        }.get(period, 86400)
        
        self.redis.expire(key, ttl)

    async def get_metric(self, metric_name: str, period: str = "daily") -> Decimal:
        """
        Get metric value (O(1) query)
        
        Returns: Current value
        """
        key = f"metrics:{period}:{metric_name}"
        value = self.redis.get(key)
        
        return Decimal(value) if value else Decimal("0.00")

    async def get_all_metrics(self, period: str = "daily") -> Dict[str, Decimal]:
        """Get all metrics for period"""
        pattern = f"metrics:{period}:*"
        keys = self.redis.keys(pattern)
        
        metrics = {}
        for key in keys:
            metric_name = key.split(":")[-1]
            value = self.redis.get(key)
            metrics[metric_name] = Decimal(value) if value else Decimal("0.00")
        
        return metrics

    async def reset_period(self, period: str = "daily"):
        """Reset all metrics for period (called at period boundary)"""
        pattern = f"metrics:{period}:*"
        keys = self.redis.keys(pattern)
        
        if keys:
            self.redis.delete(*keys)
            print(f"🔄 IncrementalAggregator: Reset {len(keys)} metrics for {period}")

    async def on_ride_completed(self, ride_data: Dict[str, Any]):
        """
        Update metrics when ride completes (event-driven)
        
        Called by: Treasurer agent after payment processed
        """
        revenue = Decimal(str(ride_data.get("revenue", 0)))
        costs = Decimal(str(ride_data.get("costs", 0)))
        profit = revenue - costs
        
        # Increment all relevant metrics (O(1) each)
        await self.increment_metric("revenue", float(revenue), "daily")
        await self.increment_metric("costs", float(costs), "daily")
        await self.increment_metric("profit", float(profit), "daily")
        await self.increment_metric("rides", 1, "daily")
        
        # Also update weekly and monthly
        await self.increment_metric("revenue", float(revenue), "weekly")
        await self.increment_metric("revenue", float(revenue), "monthly")

    async def calculate_derived_metrics(self, period: str = "daily") -> Dict[str, Any]:
        """Calculate derived metrics from base metrics"""
        metrics = await self.get_all_metrics(period)
        
        revenue = metrics.get("revenue", Decimal("0"))
        costs = metrics.get("costs", Decimal("0"))
        profit = metrics.get("profit", Decimal("0"))
        rides = metrics.get("rides", Decimal("0"))
        
        return {
            "revenue": revenue,
            "costs": costs,
            "profit": profit,
            "rides": int(rides),
            "profit_margin": float(profit / revenue * 100) if revenue > 0 else 0.0,
            "revenue_per_ride": float(revenue / rides) if rides > 0 else 0.0,
            "cost_per_ride": float(costs / rides) if rides > 0 else 0.0,
        }

    async def increment_by_region(self, metric_name: str, value: float, region: str, period: str = "daily"):
        """Increment metric by geographic region - O(1)"""
        key = f"metrics:{period}:{region}:{metric_name}"
        self.redis.incrbyfloat(key, value)
        self.redis.expire(key, 86400 * 2)

    async def increment_by_vehicle_type(self, metric_name: str, value: float, vehicle_type: str, period: str = "daily"):
        """Increment metric by vehicle type - O(1)"""
        key = f"metrics:{period}:vehicle:{vehicle_type}:{metric_name}"
        self.redis.incrbyfloat(key, value)
        self.redis.expire(key, 86400 * 2)

    async def get_geographic_metrics(self, region: str, period: str = "daily") -> Dict[str, Decimal]:
        """Get metrics for specific region - O(1) lookup"""
        pattern = f"metrics:{period}:{region}:*"
        keys = self.redis.keys(pattern)
        
        metrics = {}
        for key in keys:
            metric_name = key.split(":")[-1]
            value = self.redis.get(key)
            metrics[metric_name] = Decimal(value) if value else Decimal("0.00")
        
        return metrics

    async def get_vehicle_type_metrics(self, vehicle_type: str, period: str = "daily") -> Dict[str, Decimal]:
        """Get metrics for specific vehicle type - O(1) lookup"""
        pattern = f"metrics:{period}:vehicle:{vehicle_type}:*"
        keys = self.redis.keys(pattern)
        
        metrics = {}
        for key in keys:
            metric_name = key.split(":")[-1]
            value = self.redis.get(key)
            metrics[metric_name] = Decimal(value) if value else Decimal("0.00")
        
        return metrics

"""
Prometheus Live Queries integration for real-time monitoring.

Uses Grafana's Live API to stream real-time metrics without polling.
"""

import httpx
from typing import AsyncGenerator, Dict, Any, Optional
from shared.logger import logger
from shared.service_discovery import ServiceDiscovery


class PrometheusLiveQueries:
    """
    Prometheus Live Queries via Grafana for real-time monitoring.
    """
    
    def __init__(self):
        self.grafana_url: Optional[str] = None
        self.client: Optional[httpx.AsyncClient] = None
    
    async def initialize(self):
        """Initialize Grafana client."""
        dashboards = ServiceDiscovery.get_dashboard_urls()
        self.grafana_url = dashboards.get("grafana", "http://grafana:3000")
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def stream_live_traffic(
        self,
        query: str,
        interval: int = 2
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream live traffic metrics via Prometheus query.
        
        Uses Grafana's Live API to push updates every 'interval' seconds.
        
        Args:
            query: Prometheus query (e.g., 'rate(maps_ride_requests_total[5m])')
            interval: Update interval in seconds (default: 2)
        """
        if not self.client or not self.grafana_url:
            await self.initialize()
        
        try:
            while True:
                # Execute Prometheus query via Grafana API
                response = await self.client.get(
                    f"{self.grafana_url}/api/datasources/proxy/1/api/v1/query",
                    params={"query": query}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    yield {
                        "timestamp": data.get("data", {}).get("result", []),
                        "query": query
                    }
                else:
                    logger.warning(f"Prometheus query failed: {response.status_code}")
                    yield {"error": f"Query failed: {response.status_code}"}
                
                # Debounce: Wait before next query
                import asyncio
                await asyncio.sleep(interval)
        
        except Exception as e:
            logger.error(f"Live query stream error: {e}")
            yield {"error": str(e)}
    
    async def get_system_health(
        self,
        agent_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get system health metrics via Prometheus.
        
        Args:
            agent_name: Optional agent name filter
            
        Returns:
            System health metrics
        """
        if not self.client or not self.grafana_url:
            await self.initialize()
        
        queries = {
            "agent_heartbeat": "navigate_agent_heartbeat",
            "http_requests": "rate(navigate_http_requests_total[5m])",
            "errors": "rate(navigate_errors_total[5m])"
        }
        
        if agent_name:
            queries = {k: f"{v}{{agent_name=\"{agent_name}\"}}" for k, v in queries.items()}
        
        results = {}
        
        for metric_name, query in queries.items():
            try:
                response = await self.client.get(
                    f"{self.grafana_url}/api/datasources/proxy/1/api/v1/query",
                    params={"query": query}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    results[metric_name] = data.get("data", {}).get("result", [])
            except Exception as e:
                logger.error(f"Failed to query {metric_name}: {e}")
                results[metric_name] = {"error": str(e)}
        
        return results
    
    async def close(self):
        """Close HTTP client."""
        if self.client:
            await self.client.aclose()

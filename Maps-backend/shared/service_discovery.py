"""
Dynamic Service Discovery - Resolves service URLs at runtime.

Supports:
- Environment variables (default)
- Consul service registry
- Etcd service registry
"""

import os
from typing import Dict, Optional
from functools import lru_cache
import httpx
from shared.logger import logger


class ServiceDiscovery:
    """
    Dynamic service discovery with fallback to environment variables.
    """
    
    _cache: Dict[str, str] = {}
    _consul_client: Optional[httpx.AsyncClient] = None
    _etcd_client: Optional[httpx.AsyncClient] = None
    
    @staticmethod
    def _get_discovery_method() -> str:
        """Get service discovery method from environment."""
        return os.getenv("SERVICE_DISCOVERY", "ENV").upper()
    
    @staticmethod
    async def get_service_url(service_name: str) -> str:
        """
        Get service URL with dynamic discovery.
        
        Priority:
        1. Service registry (Consul/Etcd) if configured
        2. Environment variable (SERVICE_NAME_URL)
        3. Docker DNS fallback (service_name:8000)
        
        Args:
            service_name: Service name (e.g., 'grafana', 'offer-management')
            
        Returns:
            Service URL
        """
        # Check cache first
        if service_name in ServiceDiscovery._cache:
            return ServiceDiscovery._cache[service_name]
        
        method = ServiceDiscovery._get_discovery_method()
        url = None
        
        if method == "CONSUL":
            url = await ServiceDiscovery._get_from_consul(service_name)
        elif method == "ETCD":
            url = await ServiceDiscovery._get_from_etcd(service_name)
        
        # Fallback to environment variable
        if not url:
            env_key = f"{service_name.upper().replace('-', '_')}_URL"
            url = os.getenv(env_key)
        
        # Final fallback to Docker DNS
        if not url:
            # Default port mapping
            port = os.getenv(f"{service_name.upper().replace('-', '_')}_PORT", "8000")
            url = f"http://{service_name}:{port}"
        
        # Cache the result
        ServiceDiscovery._cache[service_name] = url
        logger.debug(f"Resolved {service_name} -> {url} (method: {method})")
        
        return url
    
    @staticmethod
    async def _get_from_consul(service_name: str) -> Optional[str]:
        """Get service URL from Consul."""
        try:
            consul_host = os.getenv("CONSUL_HOST", "consul:8500")
            consul_url = f"http://{consul_host}/v1/health/service/{service_name}?passing=true"
            
            if ServiceDiscovery._consul_client is None:
                ServiceDiscovery._consul_client = httpx.AsyncClient(timeout=2.0)
            
            response = await ServiceDiscovery._consul_client.get(consul_url)
            if response.status_code == 200:
                services = response.json()
                if services:
                    service = services[0]
                    address = service["Service"]["Address"] or service["Node"]["Address"]
                    port = service["Service"]["Port"]
                    return f"http://{address}:{port}"
        except Exception as e:
            logger.warning(f"Consul discovery failed for {service_name}: {e}")
        
        return None
    
    @staticmethod
    async def _get_from_etcd(service_name: str) -> Optional[str]:
        """Get service URL from Etcd."""
        try:
            etcd_host = os.getenv("ETCD_HOST", "etcd:2379")
            etcd_url = f"http://{etcd_host}/v3/kv/range"
            
            if ServiceDiscovery._etcd_client is None:
                ServiceDiscovery._etcd_client = httpx.AsyncClient(timeout=2.0)
            
            # Etcd v3 API requires base64-encoded key
            import base64
            key = base64.b64encode(f"/services/{service_name}/url".encode()).decode()
            
            response = await ServiceDiscovery._etcd_client.post(
                etcd_url,
                json={"key": key}
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("kvs"):
                    value = base64.b64decode(data["kvs"][0]["value"]).decode()
                    return value
        except Exception as e:
            logger.warning(f"Etcd discovery failed for {service_name}: {e}")
        
        return None
    
    @staticmethod
    def get_dashboard_urls() -> Dict[str, str]:
        """
        Get dashboard URLs from environment or service registry.
        
        Returns:
            Dictionary of dashboard name -> URL
        """
        dashboards = {}
        
        # Grafana
        grafana_url = os.getenv("GRAFANA_URL", "http://grafana:3000")
        dashboards["grafana"] = grafana_url
        
        # Offer Management
        offer_url = os.getenv("OFFER_MANAGEMENT_URL", "http://offer-management:8000")
        dashboards["offers"] = offer_url
        
        # Vehicle Config (if exists)
        vehicle_config_url = os.getenv("VEHICLE_CONFIG_URL")
        if vehicle_config_url:
            dashboards["vehicle-config"] = vehicle_config_url
        
        return dashboards
    
    @staticmethod
    def clear_cache():
        """Clear service URL cache."""
        ServiceDiscovery._cache.clear()
        logger.info("Service discovery cache cleared")
    
    @staticmethod
    async def close():
        """Close HTTP clients."""
        if ServiceDiscovery._consul_client:
            await ServiceDiscovery._consul_client.aclose()
        if ServiceDiscovery._etcd_client:
            await ServiceDiscovery._etcd_client.aclose()

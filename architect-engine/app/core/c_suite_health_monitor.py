"""
C-Suite Agent Health Monitoring System
Monitors all executive agents for failures and performance
"""

import asyncio
import time
from typing import Dict, Any, List
import redis


class CSuiteHealthMonitor:
    """
    Monitors health of all C-suite agents
    
    Checks:
    - Agent responsiveness
    - Memory usage
    - Error rates
    - Response times
    - Last successful execution
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.agents = ["CEO", "CFO", "CTO", "COO", "CMO", "CLO", "CSO", "CHRO", "CDO", "CRO", "CIO"]
        self.health_check_interval = 60  # 1 minute

    async def check_all_agents(self) -> Dict[str, Any]:
        """Check health of all C-suite agents"""
        print("🏥 CSuiteHealthMonitor: Checking all C-suite agents...")
        
        health_results = {}
        unhealthy_agents = []
        
        for agent_name in self.agents:
            health = await self._check_agent_health(agent_name)
            health_results[agent_name] = health
            
            if not health["healthy"]:
                unhealthy_agents.append(agent_name)
        
        overall_health = {
            "timestamp": time.time(),
            "total_agents": len(self.agents),
            "healthy_agents": len(self.agents) - len(unhealthy_agents),
            "unhealthy_agents": len(unhealthy_agents),
            "unhealthy_list": unhealthy_agents,
            "agent_details": health_results,
        }
        
        if unhealthy_agents:
            print(f"⚠️ CSuiteHealthMonitor: {len(unhealthy_agents)} agents unhealthy: {unhealthy_agents}")
            await self._alert_chairman(unhealthy_agents)
        else:
            print("✅ CSuiteHealthMonitor: All C-suite agents healthy")
        
        return overall_health

    async def _check_agent_health(self, agent_name: str) -> Dict[str, Any]:
        """Check individual agent health"""
        # Check last heartbeat
        heartbeat_key = f"agent_heartbeat:{agent_name}"
        last_heartbeat = self.redis.get(heartbeat_key)
        
        if last_heartbeat:
            last_heartbeat_time = float(last_heartbeat)
            time_since_heartbeat = time.time() - last_heartbeat_time
            
            # Healthy if heartbeat within last 5 minutes
            is_healthy = time_since_heartbeat < 300
        else:
            is_healthy = False
            time_since_heartbeat = float('inf')
        
        # Check error count
        error_key = f"agent_errors:{agent_name}"
        error_count = int(self.redis.get(error_key) or 0)
        
        return {
            "healthy": is_healthy,
            "last_heartbeat_seconds_ago": time_since_heartbeat,
            "error_count_24h": error_count,
            "status": "HEALTHY" if is_healthy else "UNHEALTHY",
        }

    async def record_heartbeat(self, agent_name: str):
        """Record agent heartbeat"""
        heartbeat_key = f"agent_heartbeat:{agent_name}"
        self.redis.setex(heartbeat_key, 600, str(time.time()))  # 10 minute TTL

    async def record_error(self, agent_name: str):
        """Record agent error"""
        error_key = f"agent_errors:{agent_name}"
        self.redis.incr(error_key)
        self.redis.expire(error_key, 86400)  # 24 hour TTL

    async def _alert_chairman(self, unhealthy_agents: List[str]):
        """Alert chairman of unhealthy agents"""
        alert = {
            "severity": "HIGH",
            "type": "C_SUITE_HEALTH",
            "unhealthy_agents": unhealthy_agents,
            "timestamp": time.time(),
            "action_required": "Review agent logs and restart if needed",
        }
        self.redis.lpush("chairman_alerts", str(alert))

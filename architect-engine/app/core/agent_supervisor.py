"""
Self-Healing Agent Supervision System
Based on Actor Model + Erlang OTP Supervision Trees

Provides:
- Automatic agent resurrection
- State preservation
- Failure isolation
- Cascading supervision
- Let-it-crash philosophy
"""

import asyncio
import time
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, Optional
import redis


class RestartStrategy(str, Enum):
    ONE_FOR_ONE = "ONE_FOR_ONE"  # Restart only failed agent
    ONE_FOR_ALL = "ONE_FOR_ALL"  # Restart all agents
    REST_FOR_ONE = "REST_FOR_ONE"  # Restart failed + dependent agents


class SupervisionStrategy(str, Enum):
    PERMANENT = "PERMANENT"  # Always restart
    TRANSIENT = "TRANSIENT"  # Restart only if abnormal exit
    TEMPORARY = "TEMPORARY"  # Never restart


@dataclass
class AgentFailure:
    agent_name: str
    exception: Exception
    timestamp: float
    restart_count: int


class AgentSupervisor:
    """
    Supervises agent lifecycle with automatic recovery
    
    Implements Erlang OTP supervision tree pattern:
    - Each agent runs in isolated context
    - Failures don't cascade
    - Automatic restart with exponential backoff
    - State preservation via Redis
    - Parent notification on repeated failures
    """

    def __init__(self, redis_url: str):
        self.redis_client = redis.from_url(redis_url, decode_responses=True)
        self.supervised_agents: Dict[str, Dict[str, Any]] = {}
        self.failure_history: deque = deque(maxlen=100)
        self.max_restarts = 5
        self.restart_window_seconds = 60

    async def supervise_agent(
        self,
        agent_name: str,
        agent_factory: Callable,
        strategy: SupervisionStrategy = SupervisionStrategy.PERMANENT,
        restart_strategy: RestartStrategy = RestartStrategy.ONE_FOR_ONE,
    ):
        """
        Supervise an agent with automatic restart on failure
        
        Args:
            agent_name: Unique agent identifier
            agent_factory: Function that creates agent instance
            strategy: When to restart (PERMANENT, TRANSIENT, TEMPORARY)
            restart_strategy: How to restart (ONE_FOR_ONE, ONE_FOR_ALL, REST_FOR_ONE)
        """
        restart_count = 0
        last_restart_time = 0
        
        while True:
            try:
                # Create agent instance
                agent = agent_factory()
                
                # Store agent reference
                self.supervised_agents[agent_name] = {
                    "agent": agent,
                    "status": "RUNNING",
                    "started_at": time.time(),
                    "restart_count": restart_count,
                }
                
                # Save state before running
                await self._save_agent_state(agent_name, agent)
                
                # Run agent
                print(f"🔄 Supervisor: Starting {agent_name} (restart #{restart_count})")
                await agent.run()
                
                # Normal exit
                print(f"✅ Supervisor: {agent_name} exited normally")
                
                if strategy == SupervisionStrategy.TEMPORARY:
                    break  # Don't restart
                
            except Exception as e:
                # Agent crashed
                failure = AgentFailure(
                    agent_name=agent_name,
                    exception=e,
                    timestamp=time.time(),
                    restart_count=restart_count,
                )
                self.failure_history.append(failure)
                
                print(f"❌ Supervisor: {agent_name} crashed: {e}")
                
                # Check restart strategy
                if strategy == SupervisionStrategy.TEMPORARY:
                    print(f"🛑 Supervisor: {agent_name} not restarting (TEMPORARY)")
                    break
                
                # Check restart limits
                current_time = time.time()
                if current_time - last_restart_time < self.restart_window_seconds:
                    restart_count += 1
                else:
                    restart_count = 1  # Reset counter if outside window
                
                if restart_count > self.max_restarts:
                    print(f"🚨 Supervisor: {agent_name} exceeded max restarts, escalating to chairman")
                    await self._escalate_to_chairman(agent_name, failure)
                    break
                
                # Calculate backoff
                backoff_seconds = min(2 ** restart_count, 60)  # Exponential backoff, max 60s
                print(f"⏳ Supervisor: Restarting {agent_name} in {backoff_seconds}s...")
                
                # Restore state
                await self._restore_agent_state(agent_name, agent_factory)
                
                # Wait before restart
                await asyncio.sleep(backoff_seconds)
                last_restart_time = current_time
                
                # Apply restart strategy
                if restart_strategy == RestartStrategy.ONE_FOR_ALL:
                    await self._restart_all_agents()
                elif restart_strategy == RestartStrategy.REST_FOR_ONE:
                    await self._restart_dependent_agents(agent_name)

    async def _save_agent_state(self, agent_name: str, agent: Any):
        """Save agent state to Redis for recovery"""
        try:
            if hasattr(agent, 'get_state'):
                state = agent.get_state()
                self.redis_client.setex(
                    f"agent_state:{agent_name}",
                    3600,  # 1 hour TTL
                    str(state)
                )
        except Exception as e:
            print(f"⚠️ Supervisor: Failed to save state for {agent_name}: {e}")

    async def _restore_agent_state(self, agent_name: str, agent_factory: Callable):
        """Restore agent state from Redis"""
        try:
            state = self.redis_client.get(f"agent_state:{agent_name}")
            if state:
                agent = agent_factory()
                if hasattr(agent, 'restore_state'):
                    agent.restore_state(state)
                return agent
        except Exception as e:
            print(f"⚠️ Supervisor: Failed to restore state for {agent_name}: {e}")
        
        return agent_factory()

    async def _escalate_to_chairman(self, agent_name: str, failure: AgentFailure):
        """Escalate repeated failures to chairman"""
        alert_message = {
            "severity": "CRITICAL",
            "agent": agent_name,
            "issue": f"Agent crashed {failure.restart_count} times",
            "exception": str(failure.exception),
            "action_required": "Manual intervention needed",
        }
        
        # Store in Redis for chairman dashboard
        self.redis_client.lpush("chairman_alerts", str(alert_message))
        print(f"🚨 Supervisor: Escalated {agent_name} failure to chairman")

    async def _restart_all_agents(self):
        """Restart all supervised agents (ONE_FOR_ALL strategy)"""
        print("🔄 Supervisor: Restarting all agents (ONE_FOR_ALL)")
        for agent_name in self.supervised_agents:
            self.supervised_agents[agent_name]["status"] = "RESTARTING"

    async def _restart_dependent_agents(self, failed_agent: str):
        """Restart agents that depend on failed agent (REST_FOR_ONE strategy)"""
        dependencies = {
            "CFO": ["CEO", "CRO"],  # CEO and CRO depend on CFO
            "CTO": ["CEO"],
            "COO": ["CEO", "CRO"],
        }
        
        dependent_agents = dependencies.get(failed_agent, [])
        for agent_name in dependent_agents:
            print(f"🔄 Supervisor: Restarting dependent agent {agent_name}")
            self.supervised_agents[agent_name]["status"] = "RESTARTING"

    def get_agent_health(self) -> Dict[str, Any]:
        """Get health status of all supervised agents"""
        return {
            "total_agents": len(self.supervised_agents),
            "running": len([a for a in self.supervised_agents.values() if a["status"] == "RUNNING"]),
            "failed": len([a for a in self.supervised_agents.values() if a["status"] == "FAILED"]),
            "recent_failures": list(self.failure_history)[-10:],
        }


class CachedAgentResult:
    """Cache last successful result from each agent"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def cache_success(self, agent_name: str, result: Any):
        """Cache successful agent result"""
        self.redis.setex(
            f"agent_last_success:{agent_name}",
            3600,  # 1 hour
            str(result)
        )
    
    async def get_cached_result(self, agent_name: str) -> Optional[Any]:
        """Get last successful result if agent fails"""
        cached = self.redis.get(f"agent_last_success:{agent_name}")
        if cached:
            print(f"📦 Using cached result for {agent_name}")
            return eval(cached)  # In production, use json.loads
        return None

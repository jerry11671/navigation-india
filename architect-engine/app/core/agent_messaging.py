"""
Cross-Agent Communication Protocol
Direct agent-to-agent messaging without CEO bottleneck
"""

import asyncio
from typing import Any, Dict, Optional
import redis


class AgentMessaging:
    """
    Direct agent-to-agent communication
    
    Theory: Publish-subscribe pattern with message routing
    Agents can communicate directly without CEO bottleneck
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def send_message(
        self,
        from_agent: str,
        to_agent: str,
        message_type: str,
        payload: Dict[str, Any],
    ):
        """Send message from one agent to another"""
        message = {
            "from": from_agent,
            "to": to_agent,
            "type": message_type,
            "payload": payload,
            "timestamp": asyncio.get_event_loop().time(),
        }
        
        # Publish to agent's inbox
        inbox_key = f"agent_inbox:{to_agent}"
        self.redis.lpush(inbox_key, str(message))
        
        # Notify CEO (observability, not bottleneck)
        self.redis.lpush("ceo_notifications", f"{from_agent} → {to_agent}: {message_type}")
        
        print(f"📨 AgentMessaging: {from_agent} → {to_agent} ({message_type})")

    async def receive_messages(self, agent_name: str) -> list:
        """Receive messages for agent"""
        inbox_key = f"agent_inbox:{agent_name}"
        messages = self.redis.lrange(inbox_key, 0, -1)
        self.redis.delete(inbox_key)
        
        return [eval(m) for m in messages]

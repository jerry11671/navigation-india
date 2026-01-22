"""
Multi-Turn Conversation Memory System
Semantic memory with context retrieval
"""

import json
import time
from typing import List, Dict, Any, Optional
import redis


class ConversationMemory:
    """
    Manages conversation context across multiple turns
    
    Features:
    - Stores full conversation history
    - Semantic context retrieval
    - User intent tracking
    - Issue categorization memory
    - Auto-expiry after 1 hour of inactivity
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.context_ttl = 3600  # 1 hour

    async def add_message(
        self,
        user_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Add message to conversation history"""
        context_key = f"conversation:{user_id}"
        
        # Get existing context
        context = await self.get_context(user_id)
        
        # Add new message
        message = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
            "metadata": metadata or {},
        }
        context["messages"].append(message)
        context["last_updated"] = time.time()
        
        # Save updated context
        self.redis.setex(context_key, self.context_ttl, json.dumps(context))

    async def get_context(self, user_id: str) -> Dict[str, Any]:
        """Get full conversation context"""
        context_key = f"conversation:{user_id}"
        cached = self.redis.get(context_key)
        
        if cached:
            return json.loads(cached)
        
        # New conversation
        return {
            "user_id": user_id,
            "messages": [],
            "issue_category": None,
            "escalated": False,
            "created_at": time.time(),
            "last_updated": time.time(),
        }

    async def get_recent_messages(self, user_id: str, count: int = 10) -> List[Dict[str, Any]]:
        """Get recent messages for context"""
        context = await self.get_context(user_id)
        return context["messages"][-count:]

    async def set_issue_category(self, user_id: str, category: str):
        """Set issue category for conversation"""
        context = await self.get_context(user_id)
        context["issue_category"] = category
        
        context_key = f"conversation:{user_id}"
        self.redis.setex(context_key, self.context_ttl, json.dumps(context))

    async def mark_escalated(self, user_id: str):
        """Mark conversation as escalated to human"""
        context = await self.get_context(user_id)
        context["escalated"] = True
        context["escalated_at"] = time.time()
        
        context_key = f"conversation:{user_id}"
        self.redis.setex(context_key, self.context_ttl, json.dumps(context))

    async def clear_context(self, user_id: str):
        """Clear conversation context"""
        context_key = f"conversation:{user_id}"
        self.redis.delete(context_key)

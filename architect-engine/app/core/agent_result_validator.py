"""
Agent Result Validation System
Validates structure and content of agent responses
"""

from typing import Any, Dict, List


class AgentResultValidator:
    """
    Validates agent consultation results
    
    Prevents runtime errors from malformed agent responses
    """

    REQUIRED_KEYS = {
        "CFO": ["agent", "analysis", "recommendation"],
        "CTO": ["agent", "analysis", "recommendation"],
        "COO": ["agent", "analysis", "recommendation"],
        "CMO": ["agent", "analysis", "recommendation"],
        "CLO": ["agent", "analysis", "recommendation"],
        "CSO": ["agent", "analysis", "recommendation"],
    }

    @staticmethod
    def validate(agent_name: str, result: Any) -> bool:
        """Validate agent result structure"""
        if not isinstance(result, dict):
            print(f"⚠️ Validator: {agent_name} returned non-dict: {type(result)}")
            return False
        
        required = AgentResultValidator.REQUIRED_KEYS.get(agent_name, [])
        
        for key in required:
            if key not in result:
                print(f"⚠️ Validator: {agent_name} missing key: {key}")
                return False
        
        return True

    @staticmethod
    def get_safe_default(agent_name: str) -> Dict[str, Any]:
        """Get safe default response for agent"""
        return {
            "agent": agent_name,
            "analysis": {"error": "Agent failed to respond"},
            "recommendation": "NEUTRAL",
        }

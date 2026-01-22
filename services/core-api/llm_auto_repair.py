"""
LLM-Powered Auto-Repair System
Intelligent decision-making for system recovery
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
import httpx
import redis
from config import get_config

config = get_config()
logger = logging.getLogger(__name__)

# ============================================================================
# LLM INTEGRATION FOR AUTO-REPAIR DECISIONS
# ============================================================================

class LLMAutoRepair:
    """
    AI-powered auto-repair decision engine
    Uses LLM to analyze issues and recommend fixes
    """
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.llm_endpoint = None  # Will be set from dynamic config
        self.llm_api_key = None
        self.llm_model = "gpt-4"
        self.enabled = False
        
        # Load from dynamic config
        self._load_llm_config()
        
    def _load_llm_config(self):
        """Load LLM config from Redis - O(1)"""
        try:
            config_data = self.redis.get("system:config:llm")
            if config_data:
                llm_config = json.loads(config_data)
                self.llm_endpoint = llm_config.get("endpoint")
                self.llm_api_key = llm_config.get("api_key")
                self.llm_model = llm_config.get("model", "gpt-4")
                self.enabled = llm_config.get("enabled", False)
                logger.info("LLM auto-repair config loaded from Redis")
        except Exception as e:
            logger.warning(f"LLM config not available: {e}")
    
    async def analyze_system_issue(
        self,
        issue_type: str,
        metrics: Dict,
        recent_logs: List[str],
        context: Dict
    ) -> Dict[str, Any]:
        """
        Analyze system issue using LLM
        Returns recommended actions
        """
        if not self.enabled or not self.llm_endpoint or not self.llm_api_key:
            return {
                "llm_available": False,
                "fallback_action": self._get_rule_based_action(issue_type, metrics),
                "message": "LLM not configured - using rule-based fallback"
            }
        
        # Construct prompt for LLM
        prompt = self._build_analysis_prompt(issue_type, metrics, recent_logs, context)
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.llm_endpoint,
                    headers={
                        "Authorization": f"Bearer {self.llm_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.llm_model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are an expert system administrator for a ride-sharing platform. Analyze issues and recommend precise recovery actions."
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        "temperature": 0.3,  # Low temperature for consistent decisions
                        "max_tokens": 500
                    }
                )
                
                if response.status_code == 200:
                    llm_response = response.json()
                    recommendation = llm_response["choices"][0]["message"]["content"]
                    
                    # Parse LLM recommendation
                    action = self._parse_llm_recommendation(recommendation)
                    
                    # Log LLM decision
                    self._log_llm_decision(issue_type, prompt, recommendation, action)
                    
                    return {
                        "llm_available": True,
                        "recommended_action": action,
                        "reasoning": recommendation,
                        "confidence": "high"
                    }
                else:
                    logger.error(f"LLM API error: {response.status_code}")
                    return self._get_rule_based_fallback(issue_type, metrics)
                    
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return self._get_rule_based_fallback(issue_type, metrics)
    
    def _build_analysis_prompt(
        self,
        issue_type: str,
        metrics: Dict,
        recent_logs: List[str],
        context: Dict
    ) -> str:
        """Build detailed prompt for LLM analysis"""
        prompt = f"""
SYSTEM ISSUE DETECTED:
Type: {issue_type}
Timestamp: {datetime.utcnow().isoformat()}

CURRENT METRICS:
{json.dumps(metrics, indent=2)}

RECENT ERROR LOGS (last 10):
{chr(10).join(recent_logs[-10:])}

SYSTEM CONTEXT:
- Environment: {context.get('environment', 'unknown')}
- Service: {context.get('service_name', 'unknown')}
- Current Load: {context.get('current_load', 'unknown')}
- Uptime: {context.get('uptime', 'unknown')}

AVAILABLE ACTIONS:
1. restart_service - Restart the affected service
2. scale_up - Increase container replicas
3. scale_down - Decrease container replicas
4. clear_cache - Clear Redis cache
5. restart_redis - Restart Redis container
6. restart_postgres - Restart PostgreSQL container
7. enable_circuit_breaker - Enable circuit breaker for failing service
8. increase_timeout - Increase service timeout
9. alert_ops_team - Escalate to operations team
10. do_nothing - Issue is self-healing

Please analyze and respond in JSON format:
{{
    "action": "action_name",
    "severity": "low|medium|high|critical",
    "reasoning": "brief explanation",
    "estimated_downtime": "0s|30s|2m|etc",
    "risk_level": "low|medium|high"
}}
"""
        return prompt
    
    def _parse_llm_recommendation(self, recommendation: str) -> Dict:
        """Parse LLM response into structured action"""
        try:
            # Try to extract JSON from response
            start = recommendation.find("{")
            end = recommendation.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = recommendation[start:end]
                return json.loads(json_str)
            else:
                # Fallback parsing
                return {
                    "action": "alert_ops_team",
                    "severity": "medium",
                    "reasoning": recommendation[:200],
                    "risk_level": "medium"
                }
        except Exception as e:
            logger.error(f"Failed to parse LLM recommendation: {e}")
            return {
                "action": "alert_ops_team",
                "severity": "medium",
                "reasoning": "LLM parsing failed",
                "risk_level": "low"
            }
    
    def _get_rule_based_fallback(self, issue_type: str, metrics: Dict) -> Dict:
        """Rule-based fallback when LLM unavailable"""
        action = self._get_rule_based_action(issue_type, metrics)
        return {
            "llm_available": False,
            "recommended_action": action,
            "reasoning": "Rule-based fallback decision",
            "confidence": "medium"
        }
    
    def _get_rule_based_action(self, issue_type: str, metrics: Dict) -> Dict:
        """Simple rule-based decision tree"""
        if issue_type == "high_error_rate":
            error_rate = metrics.get("error_rate", 0)
            if error_rate > 50:
                return {"action": "restart_service", "severity": "high"}
            elif error_rate > 20:
                return {"action": "enable_circuit_breaker", "severity": "medium"}
            else:
                return {"action": "do_nothing", "severity": "low"}
                
        elif issue_type == "high_latency":
            latency = metrics.get("avg_latency_ms", 0)
            if latency > 5000:
                return {"action": "scale_up", "severity": "high"}
            elif latency > 2000:
                return {"action": "clear_cache", "severity": "medium"}
            else:
                return {"action": "do_nothing", "severity": "low"}
                
        elif issue_type == "connection_pool_exhausted":
            return {"action": "restart_service", "severity": "critical"}
            
        elif issue_type == "memory_leak":
            return {"action": "restart_service", "severity": "high"}
            
        elif issue_type == "disk_full":
            return {"action": "alert_ops_team", "severity": "critical"}
            
        else:
            return {"action": "alert_ops_team", "severity": "medium"}
    
    def _log_llm_decision(
        self,
        issue_type: str,
        prompt: str,
        recommendation: str,
        action: Dict
    ):
        """Log LLM decision for audit - O(1)"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "issue_type": issue_type,
            "llm_model": self.llm_model,
            "prompt_length": len(prompt),
            "recommendation": recommendation,
            "parsed_action": action
        }
        
        # Store in Redis sorted set by timestamp
        score = datetime.utcnow().timestamp()
        self.redis.zadd(
            "system:llm_decisions",
            {json.dumps(log_entry): score}
        )
        
        # Keep only last 1000 decisions
        self.redis.zremrangebyrank("system:llm_decisions", 0, -1001)

# ============================================================================
# AUTO-REPAIR EXECUTOR
# ============================================================================

class AutoRepairExecutor:
    """
    Executes auto-repair actions based on LLM recommendations
    """
    
    def __init__(self, redis_client: redis.Redis, llm_repair: LLMAutoRepair):
        self.redis = redis_client
        self.llm_repair = llm_repair
        self.action_cooldown = 300  # 5 minutes between same actions
        
    async def execute_action(self, action: Dict, context: Dict) -> bool:
        """
        Execute recommended repair action
        Returns True if successful
        """
        action_name = action.get("action")
        
        # Check cooldown - O(1)
        cooldown_key = f"repair:cooldown:{action_name}"
        if self.redis.get(cooldown_key):
            logger.info(f"Action {action_name} in cooldown period")
            return False
        
        # Set cooldown
        self.redis.setex(cooldown_key, self.action_cooldown, "1")
        
        # Log action attempt
        self._log_action_attempt(action, context)
        
        try:
            if action_name == "restart_service":
                success = await self._restart_service(context.get("service_name"))
            elif action_name == "scale_up":
                success = await self._scale_service(context.get("service_name"), 1)
            elif action_name == "scale_down":
                success = await self._scale_service(context.get("service_name"), -1)
            elif action_name == "clear_cache":
                success = await self._clear_cache(context.get("cache_pattern", "*"))
            elif action_name == "enable_circuit_breaker":
                success = await self._enable_circuit_breaker(context.get("service_name"))
            elif action_name == "alert_ops_team":
                success = await self._alert_ops_team(action, context)
            else:
                logger.warning(f"Unknown action: {action_name}")
                success = False
            
            # Log result
            self._log_action_result(action, context, success)
            
            return success
            
        except Exception as e:
            logger.error(f"Action execution failed: {e}")
            self._log_action_result(action, context, False, str(e))
            return False
    
    async def _restart_service(self, service_name: str) -> bool:
        """Restart a Docker service"""
        logger.warning(f"Restarting service: {service_name}")
        # In production, this would call Docker API
        # For now, log the intent
        self.redis.lpush(
            "repair:actions:pending",
            json.dumps({
                "action": "restart_service",
                "service": service_name,
                "timestamp": datetime.utcnow().isoformat()
            })
        )
        return True
    
    async def _scale_service(self, service_name: str, delta: int) -> bool:
        """Scale service up or down"""
        logger.info(f"Scaling {service_name} by {delta}")
        self.redis.lpush(
            "repair:actions:pending",
            json.dumps({
                "action": "scale_service",
                "service": service_name,
                "delta": delta,
                "timestamp": datetime.utcnow().isoformat()
            })
        )
        return True
    
    async def _clear_cache(self, pattern: str) -> bool:
        """Clear Redis cache matching pattern"""
        logger.info(f"Clearing cache: {pattern}")
        cursor = 0
        deleted = 0
        while True:
            cursor, keys = self.redis.scan(cursor, match=pattern, count=100)
            if keys:
                deleted += self.redis.delete(*keys)
            if cursor == 0:
                break
        logger.info(f"Cleared {deleted} cache keys")
        return True
    
    async def _enable_circuit_breaker(self, service_name: str) -> bool:
        """Enable circuit breaker for service"""
        logger.info(f"Enabling circuit breaker for {service_name}")
        self.redis.setex(f"circuit:{service_name}", 60, "open")
        return True
    
    async def _alert_ops_team(self, action: Dict, context: Dict) -> bool:
        """Send alert to operations team"""
        alert = {
            "severity": action.get("severity", "medium"),
            "issue": context.get("issue_type"),
            "service": context.get("service_name"),
            "action_recommended": action.get("action"),
            "reasoning": action.get("reasoning"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Store in alerts queue
        self.redis.lpush("system:alerts", json.dumps(alert))
        logger.critical(f"OPS ALERT: {json.dumps(alert, indent=2)}")
        return True
    
    def _log_action_attempt(self, action: Dict, context: Dict):
        """Log repair action attempt - O(1)"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action.get("action"),
            "severity": action.get("severity"),
            "context": context,
            "status": "attempted"
        }
        
        score = datetime.utcnow().timestamp()
        self.redis.zadd(
            "repair:action_log",
            {json.dumps(log_entry): score}
        )
    
    def _log_action_result(
        self,
        action: Dict,
        context: Dict,
        success: bool,
        error: str = None
    ):
        """Log repair action result - O(1)"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action.get("action"),
            "success": success,
            "error": error,
            "context": context
        }
        
        score = datetime.utcnow().timestamp()
        self.redis.zadd(
            "repair:action_results",
            {json.dumps(log_entry): score}
        )

# ============================================================================
# MONITORING & STATS
# ============================================================================

async def get_auto_repair_stats(redis_client: redis.Redis) -> Dict:
    """Get auto-repair system statistics"""
    now = datetime.utcnow().timestamp()
    last_hour = now - 3600
    
    return {
        "llm_decisions_last_hour": redis_client.zcount("system:llm_decisions", last_hour, now),
        "actions_executed_last_hour": redis_client.zcount("repair:action_results", last_hour, now),
        "pending_actions": redis_client.llen("repair:actions:pending"),
        "active_alerts": redis_client.llen("system:alerts"),
        "llm_enabled": redis_client.exists("system:config:llm"),
        "last_decision": _get_latest_decision(redis_client),
        "success_rate": _calculate_success_rate(redis_client)
    }

def _get_latest_decision(redis_client: redis.Redis) -> Optional[Dict]:
    """Get most recent LLM decision"""
    latest = redis_client.zrevrange("system:llm_decisions", 0, 0)
    if latest:
        return json.loads(latest[0])
    return None

def _calculate_success_rate(redis_client: redis.Redis) -> float:
    """Calculate action success rate over last 24h"""
    now = datetime.utcnow().timestamp()
    last_24h = now - 86400
    
    results = redis_client.zrangebyscore("repair:action_results", last_24h, now)
    if not results:
        return 0.0
    
    successful = sum(1 for r in results if json.loads(r).get("success", False))
    return (successful / len(results)) * 100

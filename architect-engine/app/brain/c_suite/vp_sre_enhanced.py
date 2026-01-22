"""
VP SRE Enhanced - Exception Monitoring and CTO Communication

Monitors exceptions from all services and communicates with CTO for auto-fix.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis


class VP_SRE_Enhanced:
    """
    VP of Site Reliability Engineering - Enhanced with Exception Monitoring
    
    Agentic Workflow:
    1. Monitor exception queue from all services
    2. Analyze exception patterns
    3. Determine if auto-fixable
    4. Communicate with CTO for auto-fix
    5. Track fix success rate
    6. Report to CEO if critical
    
    Reports To:
    - CTO: All technical issues (with auto-fix recommendations)
    - COO: Operational impact
    - CEO: Critical outages affecting business
    """
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def monitor_exceptions(self) -> Dict[str, Any]:
        """
        Monitor exception queue and report to CTO.
        
        Called every 30 seconds.
        
        Returns:
            Monitoring summary with CTO communications
        """
        print("🔍 VP SRE: Monitoring exceptions...")
        
        # Get exceptions from queue
        exceptions = self._get_recent_exceptions(limit=100)
        
        if not exceptions:
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "exceptions_monitored": 0,
                "critical_count": 0,
                "cto_alerts_sent": 0,
            }
        
        # Analyze exceptions
        critical_exceptions = [e for e in exceptions if e.get("severity") in ["CRITICAL", "HIGH"]]
        
        # Group by exception type
        exception_patterns = self._group_exceptions_by_pattern(exceptions)
        
        # Determine auto-fixable issues
        auto_fixable = []
        manual_review = []
        
        for pattern, occurrences in exception_patterns.items():
            fix_recommendation = self._get_fix_recommendation(pattern, occurrences[0])
            
            if fix_recommendation["auto_fixable"]:
                auto_fixable.append({
                    "pattern": pattern,
                    "count": len(occurrences),
                    "fix": fix_recommendation,
                })
            else:
                manual_review.append({
                    "pattern": pattern,
                    "count": len(occurrences),
                    "requires_manual_review": True,
                })
        
        # Communicate with CTO
        cto_alerts = 0
        for issue in auto_fixable:
            await self._communicate_with_cto(issue)
            cto_alerts += 1
        
        # Report to CEO if critical
        if len(critical_exceptions) >= 5:
            await self._escalate_to_ceo(critical_exceptions)
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "exceptions_monitored": len(exceptions),
            "critical_count": len(critical_exceptions),
            "auto_fixable_issues": len(auto_fixable),
            "manual_review_required": len(manual_review),
            "cto_alerts_sent": cto_alerts,
            "patterns_detected": len(exception_patterns),
        }
    
    def _get_recent_exceptions(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent exceptions from Redis queue."""
        try:
            exceptions_raw = self.redis.lrange("vp_sre:exceptions", 0, limit - 1)
            exceptions = []
            
            for exc_raw in exceptions_raw:
                try:
                    exc_data = json.loads(exc_raw.decode() if isinstance(exc_raw, bytes) else exc_raw)
                    exceptions.append(exc_data)
                except Exception:
                    continue
            
            return exceptions
        except Exception as e:
            print(f"⚠️ VP SRE: Failed to get exceptions: {e}")
            return []
    
    def _group_exceptions_by_pattern(
        self,
        exceptions: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Group exceptions by type and message pattern."""
        patterns = {}
        
        for exc in exceptions:
            # Create pattern key from exception type + first line of message
            exc_type = exc.get("exception_type", "Unknown")
            exc_msg = exc.get("exception_message", "")
            first_line = exc_msg.split('\n')[0][:100]
            
            pattern_key = f"{exc_type}:{first_line}"
            
            if pattern_key not in patterns:
                patterns[pattern_key] = []
            
            patterns[pattern_key].append(exc)
        
        return patterns
    
    def _get_fix_recommendation(
        self,
        pattern: str,
        example_exception: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Get fix recommendation for exception pattern.
        
        Args:
            pattern: Exception pattern key
            example_exception: Example exception from this pattern
            
        Returns:
            Fix recommendation with auto-fixable flag
        """
        exc_type = example_exception.get("exception_type", "")
        exc_msg = example_exception.get("exception_message", "").lower()
        
        # Database connection errors
        if "connection" in exc_type.lower() or "connection refused" in exc_msg:
            return {
                "auto_fixable": True,
                "fix_type": "RESTART_SERVICE",
                "recommendation": "Restart database container or check connection string",
                "tech_stack": "Docker restart + connection pool reset",
                "estimated_fix_time": "30 seconds",
            }
        
        # Missing database tables
        if "does not exist" in exc_msg and ("table" in exc_msg or "relation" in exc_msg):
            return {
                "auto_fixable": True,
                "fix_type": "RUN_MIGRATIONS",
                "recommendation": "Run alembic upgrade head to create missing tables",
                "tech_stack": "Alembic migrations",
                "estimated_fix_time": "1 minute",
            }
        
        # Duplicate enum/type errors
        if "duplicate" in exc_msg or "already exists" in exc_msg:
            return {
                "auto_fixable": True,
                "fix_type": "FIX_MIGRATION",
                "recommendation": "Update migration to handle existing objects with IF NOT EXISTS",
                "tech_stack": "PostgreSQL DO $$ BEGIN ... EXCEPTION pattern",
                "estimated_fix_time": "2 minutes",
            }
        
        # Missing dependencies
        if "no module named" in exc_msg or "cannot import" in exc_msg:
            return {
                "auto_fixable": True,
                "fix_type": "INSTALL_DEPENDENCY",
                "recommendation": "Add missing dependency to pyproject.toml and rebuild",
                "tech_stack": "Poetry dependency management",
                "estimated_fix_time": "3 minutes",
            }
        
        # Type annotation errors
        if "invalid type" in exc_msg or "not a valid pydantic field" in exc_msg:
            return {
                "auto_fixable": True,
                "fix_type": "FIX_TYPE_ANNOTATION",
                "recommendation": "Fix type hints (any → Any, add proper imports)",
                "tech_stack": "Python typing module",
                "estimated_fix_time": "1 minute",
            }
        
        # Authentication errors
        if "401" in exc_msg or "unauthorized" in exc_msg:
            return {
                "auto_fixable": False,
                "fix_type": "MANUAL_REVIEW",
                "recommendation": "Check JWT secret configuration and token generation logic",
                "tech_stack": "Manual investigation required",
                "estimated_fix_time": "Manual",
            }
        
        # Default: Manual review
        return {
            "auto_fixable": False,
            "fix_type": "MANUAL_REVIEW",
            "recommendation": "Requires manual investigation",
            "tech_stack": "Manual debugging",
            "estimated_fix_time": "Manual",
        }
    
    async def _communicate_with_cto(self, issue: Dict[str, Any]) -> None:
        """
        Communicate with CTO for auto-fix.
        
        Args:
            issue: Issue details with fix recommendation
        """
        print(f"📞 VP SRE → CTO: Auto-fixable issue detected")
        print(f"   Pattern: {issue['pattern']}")
        print(f"   Occurrences: {issue['count']}")
        print(f"   Fix Type: {issue['fix']['fix_type']}")
        print(f"   Tech Stack: {issue['fix']['tech_stack']}")
        print(f"   Estimated Time: {issue['fix']['estimated_fix_time']}")
        
        # Store in CTO's inbox
        if self.redis:
            cto_task = {
                "from": "VP_SRE",
                "to": "CTO",
                "task_type": "AUTO_FIX",
                "priority": "HIGH",
                "issue": issue,
                "timestamp": datetime.utcnow().isoformat(),
            }
            
            self.redis.lpush("cto:auto_fix_queue", str(cto_task))
    
    async def _escalate_to_ceo(self, critical_exceptions: List[Dict[str, Any]]) -> None:
        """
        Escalate to CEO if critical issues detected.
        
        Args:
            critical_exceptions: List of critical exceptions
        """
        print(f"🚨 VP SRE → CEO: CRITICAL ALERT")
        print(f"   Critical Exceptions: {len(critical_exceptions)}")
        print(f"   Business Impact: MAJOR")
        
        if self.redis:
            ceo_alert = {
                "from": "VP_SRE",
                "to": "CEO",
                "alert_type": "CRITICAL_EXCEPTIONS",
                "severity": "CRITICAL",
                "exception_count": len(critical_exceptions),
                "business_impact": "MAJOR",
                "timestamp": datetime.utcnow().isoformat(),
            }
            
            self.redis.lpush("ceo:critical_alerts", str(ceo_alert))


# Module-level function
async def report_exception_to_vp_sre(
    exception: Exception,
    service_name: str,
    function_name: str,
    context: Optional[Dict[str, Any]] = None,
    redis_client: Optional[redis.Redis] = None,
) -> str:
    """
    Report exception to VP SRE.
    
    Returns:
        Exception ID
    """
    reporter = ExceptionReporter(redis_client)
    return reporter.report_exception(exception, service_name, function_name, context)

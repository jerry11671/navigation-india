"""
SVP (Senior Vice President) - System Monitoring & Failure Analysis

Reports to: CTO
Purpose: Monitor all system failures, analyze patterns, recommend fixes
Coordinates with: TechScout for latest stable technology solutions
"""

import asyncio
import json
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import redis

from app.core.config import AppConfig
from app.core.structured_logger import create_logger, LogCategory


@dataclass
class FailurePattern:
    """Identified failure pattern"""
    pattern_id: str
    error_type: str
    affected_component: str
    occurrence_count: int
    first_seen: float
    last_seen: float
    severity: str
    recommended_fix: str
    technology_update_available: bool


class SVPMonitoring:
    """
    Senior Vice President - System Monitoring
    
    Responsibilities:
    - Monitor all system logs for failures
    - Identify failure patterns
    - Analyze root causes
    - Recommend fixes to CTO
    - Coordinate with TechScout for technology solutions
    - Track fix effectiveness
    
    Reports to: CTO
    Coordinates with: TechScout, All C-Suite Agents
    """

    def __init__(self, *, config: Optional[AppConfig] = None):
        self.config = config or AppConfig.from_env()
        self.logger = create_logger("SVP_Monitoring", LogCategory.AGENT)
        
        base_dir = Path(__file__).resolve().parents[3]
        self.failure_patterns_path = base_dir / "failure_patterns.json"
        self.monitoring_reports_path = base_dir / "svp_monitoring_reports.json"
        
        self.failure_patterns: List[FailurePattern] = []
        self.monitoring_interval = 60  # 1 minute
        
        # Redis for real-time monitoring
        if self.config.redis_url:
            self.redis = redis.from_url(self.config.redis_url, decode_responses=True)
        else:
            self.redis = None

    async def monitor_system_health(self) -> Dict[str, Any]:
        """
        Continuous system health monitoring
        
        Monitors:
        - Agent failures (from agent_supervisor)
        - Service errors (from structured logs)
        - Performance degradation
        - Security incidents
        - Integration failures
        
        Returns: Health report for CTO
        """
        self.logger.info("Starting system health monitoring sweep")
        
        # Collect failures from multiple sources
        agent_failures = await self._collect_agent_failures()
        service_errors = await self._collect_service_errors()
        performance_issues = await self._collect_performance_issues()
        security_incidents = await self._collect_security_incidents()
        
        # Analyze patterns
        patterns = await self._analyze_failure_patterns(
            agent_failures + service_errors + performance_issues + security_incidents
        )
        
        # Identify critical issues
        critical_issues = [p for p in patterns if p.severity == "CRITICAL"]
        high_issues = [p for p in patterns if p.severity == "HIGH"]
        
        # Generate report for CTO
        report = {
            "timestamp": time.time(),
            "total_failures": len(agent_failures) + len(service_errors),
            "critical_issues": len(critical_issues),
            "high_issues": len(high_issues),
            "patterns_identified": len(patterns),
            "critical_patterns": [self._pattern_to_dict(p) for p in critical_issues],
            "high_patterns": [self._pattern_to_dict(p) for p in high_issues],
            "recommendations": await self._generate_recommendations(patterns),
        }
        
        self.logger.info(
            "System health monitoring complete",
            total_failures=report["total_failures"],
            critical_issues=report["critical_issues"],
            patterns=report["patterns_identified"]
        )
        
        # Alert CTO if critical issues found
        if critical_issues:
            await self._alert_cto(critical_issues)
        
        return report

    async def _collect_agent_failures(self) -> List[Dict[str, Any]]:
        """Collect agent failures from supervisor"""
        failures = []
        
        if self.redis:
            try:
                # Get agent failure history
                failure_keys = self.redis.keys("agent_errors:*")
                
                for key in failure_keys:
                    agent_name = key.split(":")[-1]
                    error_count = int(self.redis.get(key) or 0)
                    
                    if error_count > 0:
                        failures.append({
                            "type": "AGENT_FAILURE",
                            "agent": agent_name,
                            "error_count": error_count,
                            "severity": "HIGH" if error_count > 10 else "MEDIUM",
                        })
            except Exception as e:
                self.logger.error("Failed to collect agent failures", error=e)
        
        return failures

    async def _collect_service_errors(self) -> List[Dict[str, Any]]:
        """Collect service errors from logs"""
        errors = []
        
        # Parse structured logs
        log_dir = Path(__file__).resolve().parents[3] / "logs"
        if log_dir.exists():
            for log_file in log_dir.glob("*.jsonl"):
                try:
                    with open(log_file, 'r') as f:
                        for line in f:
                            try:
                                log_entry = json.loads(line)
                                if log_entry.get("level") in ["ERROR", "CRITICAL"]:
                                    errors.append({
                                        "type": "SERVICE_ERROR",
                                        "service": log_entry.get("agent"),
                                        "message": log_entry.get("message"),
                                        "error_type": log_entry.get("error", {}).get("type"),
                                        "severity": log_entry.get("level"),
                                    })
                            except json.JSONDecodeError:
                                continue
                except Exception as e:
                    self.logger.error(f"Failed to parse log file {log_file}", error=e)
        
        return errors

    async def _collect_performance_issues(self) -> List[Dict[str, Any]]:
        """Collect performance degradation issues"""
        issues = []
        
        if self.redis:
            try:
                # Check circuit breaker states
                circuit_states = self.redis.keys("circuit_breaker:*")
                
                for key in circuit_states:
                    state = self.redis.get(key)
                    if state == "OPEN":
                        service = key.split(":")[-1]
                        issues.append({
                            "type": "PERFORMANCE_DEGRADATION",
                            "service": service,
                            "issue": "Circuit breaker OPEN",
                            "severity": "HIGH",
                        })
            except Exception as e:
                self.logger.error("Failed to collect performance issues", error=e)
        
        return issues

    async def _collect_security_incidents(self) -> List[Dict[str, Any]]:
        """Collect security incidents"""
        incidents = []
        
        if self.redis:
            try:
                # Check for security alerts
                alerts = self.redis.lrange("security_alerts", 0, -1)
                
                for alert in alerts:
                    try:
                        alert_data = json.loads(alert)
                        incidents.append({
                            "type": "SECURITY_INCIDENT",
                            "severity": "CRITICAL",
                            "details": alert_data,
                        })
                    except json.JSONDecodeError:
                        continue
            except Exception as e:
                self.logger.error("Failed to collect security incidents", error=e)
        
        return incidents

    async def _analyze_failure_patterns(self, failures: List[Dict[str, Any]]) -> List[FailurePattern]:
        """
        Analyze failures to identify patterns
        
        Groups similar failures and identifies root causes
        """
        # Group by error type and component
        grouped = defaultdict(list)
        
        for failure in failures:
            key = (failure.get("type"), failure.get("agent") or failure.get("service"))
            grouped[key].append(failure)
        
        patterns = []
        
        for (error_type, component), occurrences in grouped.items():
            if len(occurrences) >= 3:  # Pattern if occurs 3+ times
                pattern = FailurePattern(
                    pattern_id=f"pattern_{int(time.time())}",
                    error_type=error_type,
                    affected_component=component,
                    occurrence_count=len(occurrences),
                    first_seen=time.time() - 3600,  # Approximate
                    last_seen=time.time(),
                    severity=self._determine_severity(occurrences),
                    recommended_fix=await self._recommend_fix(error_type, component),
                    technology_update_available=await self._check_tech_update(component),
                )
                patterns.append(pattern)
        
        return patterns

    def _determine_severity(self, occurrences: List[Dict[str, Any]]) -> str:
        """Determine pattern severity"""
        if len(occurrences) > 50:
            return "CRITICAL"
        elif len(occurrences) > 20:
            return "HIGH"
        elif len(occurrences) > 10:
            return "MEDIUM"
        else:
            return "LOW"

    async def _recommend_fix(self, error_type: str, component: str) -> str:
        """Recommend fix for failure pattern"""
        # Knowledge base of common fixes
        fixes = {
            "AGENT_FAILURE": "Restart agent with supervision tree",
            "SERVICE_ERROR": "Check service logs and restart",
            "PERFORMANCE_DEGRADATION": "Scale infrastructure or optimize code",
            "SECURITY_INCIDENT": "Immediate investigation and patch",
        }
        
        return fixes.get(error_type, "Manual investigation required")

    async def _check_tech_update(self, component: str) -> bool:
        """Check if TechScout has update available for component"""
        # In production, query TechScout's pending updates
        return False

    async def _generate_recommendations(self, patterns: List[FailurePattern]) -> List[str]:
        """Generate actionable recommendations for CTO"""
        recommendations = []
        
        for pattern in patterns:
            if pattern.severity == "CRITICAL":
                rec = f"URGENT: {pattern.affected_component} - {pattern.error_type} ({pattern.occurrence_count} occurrences)"
                recommendations.append(rec)
        
        return recommendations

    async def _alert_cto(self, critical_patterns: List[FailurePattern]):
        """Alert CTO of critical issues"""
        alert = {
            "severity": "CRITICAL",
            "source": "SVP_Monitoring",
            "critical_patterns": len(critical_patterns),
            "patterns": [self._pattern_to_dict(p) for p in critical_patterns],
            "timestamp": time.time(),
            "action_required": "Review and deploy fixes",
        }
        
        if self.redis:
            self.redis.lpush("cto_alerts", json.dumps(alert))
        
        self.logger.critical(
            f"Alerted CTO: {len(critical_patterns)} critical patterns detected",
            patterns=[p.pattern_id for p in critical_patterns]
        )

    def _pattern_to_dict(self, pattern: FailurePattern) -> Dict[str, Any]:
        """Convert pattern to dict"""
        return {
            "pattern_id": pattern.pattern_id,
            "error_type": pattern.error_type,
            "component": pattern.affected_component,
            "count": pattern.occurrence_count,
            "severity": pattern.severity,
            "fix": pattern.recommended_fix,
            "tech_update": pattern.technology_update_available,
        }

    async def coordinate_with_techscout(self, pattern: FailurePattern) -> Optional[str]:
        """
        Coordinate with TechScout to find technology solution
        
        SVP identifies problem → TechScout finds latest stable fix
        """
        self.logger.info(
            f"Coordinating with TechScout for {pattern.affected_component}",
            pattern_id=pattern.pattern_id
        )
        
        # Query TechScout for relevant updates
        # In production, this would call TechScout API
        
        return None

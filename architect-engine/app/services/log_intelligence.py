from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import AppConfig


@dataclass
class LogGap:
    gap_type: str
    severity: str
    description: str
    detected_at: float
    log_sample: str
    recommended_fix: Optional[str] = None


class LogIntelligence:
    """
    Pluggable Log Intelligence Service
    
    Detects code and data consistency issues from logs.
    Config-driven - disabled if external log source not configured.
    
    Capabilities:
    - Error pattern detection
    - Data consistency issues
    - Performance anomalies
    - Security violations
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._gaps_path = base_dir / "log_gaps.json"
        self._detected_gaps: List[LogGap] = []
        self._load_gaps()
        
        # Check if external log source is configured
        self._external_log_url = self._get_external_log_url()
        self._enabled = self._external_log_url is not None

    def _get_external_log_url(self) -> Optional[str]:
        """
        Get external log source URL from environment.
        
        Expected env var: LOG_INTELLIGENCE_URL
        """
        import os
        return os.getenv("LOG_INTELLIGENCE_URL", "").strip() or None

    def is_enabled(self) -> bool:
        """
        Check if Log Intelligence is enabled.
        """
        return self._enabled

    async def scan_logs(self, *, hours: int = 1) -> List[LogGap]:
        """
        Scan logs for gaps and issues.
        
        Args:
            hours: Number of hours of logs to scan
        
        Returns:
            List of detected gaps
        """
        if not self._enabled:
            print("⚠️ Log Intelligence: Disabled (no external log source configured)")
            return []

        print(f"🔍 Log Intelligence: Scanning last {hours} hours of logs...")

        gaps: List[LogGap] = []

        try:
            # Fetch logs from external source
            logs = await self._fetch_logs(hours=hours)
            
            # Run detection patterns
            gaps.extend(self._detect_error_patterns(logs))
            gaps.extend(self._detect_data_consistency_issues(logs))
            gaps.extend(self._detect_performance_anomalies(logs))
            gaps.extend(self._detect_security_violations(logs))
            
            # Save detected gaps
            self._detected_gaps.extend(gaps)
            self._save_gaps()

        except Exception as e:
            print(f"❌ Log Intelligence: Scan failed: {e}")

        return gaps

    async def _fetch_logs(self, *, hours: int) -> List[str]:
        """
        Fetch logs from external log source.
        
        In production, this would connect to:
        - Elasticsearch
        - CloudWatch
        - Datadog
        - Splunk
        - Custom log aggregator
        """
        if not self._external_log_url:
            return []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    self._external_log_url,
                    params={"hours": hours, "limit": 10000},
                )
                response.raise_for_status()
                data = response.json()
                return data.get("logs", [])

        except Exception as e:
            print(f"Failed to fetch logs: {e}")
            return []

    def _detect_error_patterns(self, logs: List[str]) -> List[LogGap]:
        """
        Detect common error patterns in logs.
        
        Patterns:
        - NullPointerException / AttributeError
        - Database connection failures
        - API timeout errors
        - Memory leaks
        """
        gaps: List[LogGap] = []

        error_patterns = [
            {
                "pattern": r"NullPointerException|AttributeError.*'NoneType'",
                "gap_type": "NULL_REFERENCE",
                "severity": "HIGH",
                "description": "Null reference error detected",
                "fix": "Add null checks before accessing object properties",
            },
            {
                "pattern": r"Connection.*refused|Database.*timeout",
                "gap_type": "DATABASE_CONNECTION",
                "severity": "CRITICAL",
                "description": "Database connection failure",
                "fix": "Check database connectivity and connection pool settings",
            },
            {
                "pattern": r"TimeoutError|Request.*timed out",
                "gap_type": "API_TIMEOUT",
                "severity": "MEDIUM",
                "description": "API timeout detected",
                "fix": "Increase timeout settings or optimize API performance",
            },
            {
                "pattern": r"OutOfMemoryError|MemoryError",
                "gap_type": "MEMORY_LEAK",
                "severity": "CRITICAL",
                "description": "Memory leak detected",
                "fix": "Review memory usage and implement proper cleanup",
            },
        ]

        for log_line in logs:
            for pattern_config in error_patterns:
                if re.search(pattern_config["pattern"], log_line, re.IGNORECASE):
                    gap = LogGap(
                        gap_type=pattern_config["gap_type"],
                        severity=pattern_config["severity"],
                        description=pattern_config["description"],
                        detected_at=time.time(),
                        log_sample=log_line[:200],  # First 200 chars
                        recommended_fix=pattern_config["fix"],
                    )
                    gaps.append(gap)
                    break  # Only one gap per log line

        return gaps

    def _detect_data_consistency_issues(self, logs: List[str]) -> List[LogGap]:
        """
        Detect data consistency issues.
        
        Patterns:
        - Duplicate key violations
        - Foreign key constraint failures
        - Data validation errors
        - Inconsistent state transitions
        """
        gaps: List[LogGap] = []

        consistency_patterns = [
            {
                "pattern": r"Duplicate.*key|UNIQUE.*constraint",
                "gap_type": "DUPLICATE_KEY",
                "severity": "MEDIUM",
                "description": "Duplicate key violation",
                "fix": "Check for race conditions and implement idempotency",
            },
            {
                "pattern": r"Foreign.*key.*constraint|Integrity.*constraint",
                "gap_type": "REFERENTIAL_INTEGRITY",
                "severity": "HIGH",
                "description": "Referential integrity violation",
                "fix": "Ensure related records exist before creating references",
            },
            {
                "pattern": r"Validation.*failed|Invalid.*data",
                "gap_type": "DATA_VALIDATION",
                "severity": "MEDIUM",
                "description": "Data validation error",
                "fix": "Add input validation and sanitization",
            },
        ]

        for log_line in logs:
            for pattern_config in consistency_patterns:
                if re.search(pattern_config["pattern"], log_line, re.IGNORECASE):
                    gap = LogGap(
                        gap_type=pattern_config["gap_type"],
                        severity=pattern_config["severity"],
                        description=pattern_config["description"],
                        detected_at=time.time(),
                        log_sample=log_line[:200],
                        recommended_fix=pattern_config["fix"],
                    )
                    gaps.append(gap)
                    break

        return gaps

    def _detect_performance_anomalies(self, logs: List[str]) -> List[LogGap]:
        """
        Detect performance anomalies.
        
        Patterns:
        - Slow queries (> 1s)
        - High CPU usage
        - Thread pool exhaustion
        """
        gaps: List[LogGap] = []

        performance_patterns = [
            {
                "pattern": r"Query.*took.*[2-9]\d{3,}ms|Slow.*query",
                "gap_type": "SLOW_QUERY",
                "severity": "MEDIUM",
                "description": "Slow database query detected",
                "fix": "Add database indexes or optimize query",
            },
            {
                "pattern": r"CPU.*usage.*9\d%|High.*CPU",
                "gap_type": "HIGH_CPU",
                "severity": "HIGH",
                "description": "High CPU usage detected",
                "fix": "Profile code and optimize hot paths",
            },
        ]

        for log_line in logs:
            for pattern_config in performance_patterns:
                if re.search(pattern_config["pattern"], log_line, re.IGNORECASE):
                    gap = LogGap(
                        gap_type=pattern_config["gap_type"],
                        severity=pattern_config["severity"],
                        description=pattern_config["description"],
                        detected_at=time.time(),
                        log_sample=log_line[:200],
                        recommended_fix=pattern_config["fix"],
                    )
                    gaps.append(gap)
                    break

        return gaps

    def _detect_security_violations(self, logs: List[str]) -> List[LogGap]:
        """
        Detect security violations.
        
        Patterns:
        - SQL injection attempts
        - Unauthorized access
        - Hardcoded secrets in logs
        """
        gaps: List[LogGap] = []

        security_patterns = [
            {
                "pattern": r"SQL.*injection|UNION.*SELECT",
                "gap_type": "SQL_INJECTION",
                "severity": "CRITICAL",
                "description": "Potential SQL injection attempt",
                "fix": "Use parameterized queries and input sanitization",
            },
            {
                "pattern": r"Unauthorized|403.*Forbidden|401.*Unauthorized",
                "gap_type": "UNAUTHORIZED_ACCESS",
                "severity": "HIGH",
                "description": "Unauthorized access attempt",
                "fix": "Review authentication and authorization logic",
            },
            {
                "pattern": r"sk_live_|sk_test_|password.*=|api_key.*=",
                "gap_type": "SECRET_EXPOSURE",
                "severity": "CRITICAL",
                "description": "Hardcoded secret detected in logs",
                "fix": "Remove secrets from logs and use environment variables",
            },
        ]

        for log_line in logs:
            for pattern_config in security_patterns:
                if re.search(pattern_config["pattern"], log_line, re.IGNORECASE):
                    gap = LogGap(
                        gap_type=pattern_config["gap_type"],
                        severity=pattern_config["severity"],
                        description=pattern_config["description"],
                        detected_at=time.time(),
                        log_sample=log_line[:200],
                        recommended_fix=pattern_config["fix"],
                    )
                    gaps.append(gap)
                    break

        return gaps

    def get_recent_gaps(self, *, limit: int = 10) -> List[LogGap]:
        """
        Get recent detected gaps.
        """
        return self._detected_gaps[-limit:]

    def get_gaps_by_severity(self, *, severity: str) -> List[LogGap]:
        """
        Get gaps filtered by severity.
        """
        return [g for g in self._detected_gaps if g.severity == severity]

    def _save_gaps(self) -> None:
        """
        Save detected gaps to disk.
        """
        data = [
            {
                "gap_type": g.gap_type,
                "severity": g.severity,
                "description": g.description,
                "detected_at": g.detected_at,
                "log_sample": g.log_sample,
                "recommended_fix": g.recommended_fix,
            }
            for g in self._detected_gaps
        ]

        # Keep only last 1000 gaps
        if len(data) > 1000:
            data = data[-1000:]

        self._gaps_path.parent.mkdir(parents=True, exist_ok=True)
        self._gaps_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_gaps(self) -> None:
        """
        Load detected gaps from disk.
        """
        if not self._gaps_path.exists():
            return

        try:
            data = json.loads(self._gaps_path.read_text(encoding="utf-8"))
            self._detected_gaps = [
                LogGap(
                    gap_type=g["gap_type"],
                    severity=g["severity"],
                    description=g["description"],
                    detected_at=g["detected_at"],
                    log_sample=g["log_sample"],
                    recommended_fix=g.get("recommended_fix"),
                )
                for g in data
            ]
        except Exception as e:
            print(f"Failed to load log gaps: {e}")
            self._detected_gaps = []

"""
Structured Logging System with Correlation IDs
Production-grade logging for easy failure diagnosis
"""

import json
import logging
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogCategory(str, Enum):
    AGENT = "AGENT"
    SERVICE = "SERVICE"
    DEPLOYMENT = "DEPLOYMENT"
    SECURITY = "SECURITY"
    PERFORMANCE = "PERFORMANCE"
    BUSINESS = "BUSINESS"
    INTEGRATION = "INTEGRATION"


# Context variable for correlation ID (thread-safe)
correlation_id_var: ContextVar[str] = ContextVar('correlation_id', default='')


class StructuredLogger:
    """
    Structured logging with correlation IDs and rich context
    
    Features:
    - JSON-formatted logs for easy parsing
    - Correlation IDs for request tracing
    - Severity levels
    - Category tagging
    - Agent/service identification
    - Timestamp with milliseconds
    - Stack traces for errors
    - Performance metrics
    """

    def __init__(
        self,
        name: str,
        category: LogCategory,
        log_file: Optional[Path] = None,
        console_output: bool = True,
    ):
        self.name = name
        self.category = category
        self.log_file = log_file
        self.console_output = console_output
        
        # Setup Python logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # File handler
        if log_file:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(logging.Formatter('%(message)s'))
            self.logger.addHandler(file_handler)
        
        # Console handler
        if console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(logging.Formatter('%(message)s'))
            self.logger.addHandler(console_handler)

    def _create_log_entry(
        self,
        level: LogLevel,
        message: str,
        extra: Optional[Dict[str, Any]] = None,
        error: Optional[Exception] = None,
    ) -> Dict[str, Any]:
        """Create structured log entry"""
        correlation_id = correlation_id_var.get() or str(uuid.uuid4())[:8]
        
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "timestamp_ms": int(time.time() * 1000),
            "level": level.value,
            "category": self.category.value,
            "agent": self.name,
            "correlation_id": correlation_id,
            "message": message,
        }
        
        # Add extra context
        if extra:
            entry["context"] = extra
        
        # Add error details
        if error:
            entry["error"] = {
                "type": type(error).__name__,
                "message": str(error),
                "traceback": self._get_traceback(error),
            }
        
        return entry

    def _get_traceback(self, error: Exception) -> str:
        """Get formatted traceback"""
        import traceback
        return ''.join(traceback.format_exception(type(error), error, error.__traceback__))

    def _log(self, level: LogLevel, entry: Dict[str, Any]):
        """Write log entry"""
        log_line = json.dumps(entry, default=str)
        
        if level == LogLevel.DEBUG:
            self.logger.debug(log_line)
        elif level == LogLevel.INFO:
            self.logger.info(log_line)
        elif level == LogLevel.WARNING:
            self.logger.warning(log_line)
        elif level == LogLevel.ERROR:
            self.logger.error(log_line)
        elif level == LogLevel.CRITICAL:
            self.logger.critical(log_line)

    def debug(self, message: str, **kwargs):
        """Log debug message"""
        entry = self._create_log_entry(LogLevel.DEBUG, message, extra=kwargs)
        self._log(LogLevel.DEBUG, entry)

    def info(self, message: str, **kwargs):
        """Log info message"""
        entry = self._create_log_entry(LogLevel.INFO, message, extra=kwargs)
        self._log(LogLevel.INFO, entry)

    def warning(self, message: str, **kwargs):
        """Log warning message"""
        entry = self._create_log_entry(LogLevel.WARNING, message, extra=kwargs)
        self._log(LogLevel.WARNING, entry)

    def error(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log error message"""
        entry = self._create_log_entry(LogLevel.ERROR, message, extra=kwargs, error=error)
        self._log(LogLevel.ERROR, entry)

    def critical(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log critical message"""
        entry = self._create_log_entry(LogLevel.CRITICAL, message, extra=kwargs, error=error)
        self._log(LogLevel.CRITICAL, entry)

    def agent_started(self, **kwargs):
        """Log agent startup"""
        self.info(f"{self.name} started", event="AGENT_STARTED", **kwargs)

    def agent_stopped(self, **kwargs):
        """Log agent shutdown"""
        self.info(f"{self.name} stopped", event="AGENT_STOPPED", **kwargs)

    def agent_failed(self, error: Exception, **kwargs):
        """Log agent failure"""
        self.critical(f"{self.name} failed", error=error, event="AGENT_FAILED", **kwargs)

    def operation_started(self, operation: str, **kwargs):
        """Log operation start"""
        self.info(f"Operation started: {operation}", event="OPERATION_STARTED", operation=operation, **kwargs)

    def operation_completed(self, operation: str, duration_ms: float, **kwargs):
        """Log operation completion"""
        self.info(
            f"Operation completed: {operation}",
            event="OPERATION_COMPLETED",
            operation=operation,
            duration_ms=duration_ms,
            **kwargs
        )

    def operation_failed(self, operation: str, error: Exception, **kwargs):
        """Log operation failure"""
        self.error(
            f"Operation failed: {operation}",
            error=error,
            event="OPERATION_FAILED",
            operation=operation,
            **kwargs
        )

    def performance_metric(self, metric_name: str, value: float, unit: str = "ms", **kwargs):
        """Log performance metric"""
        self.info(
            f"Performance: {metric_name} = {value}{unit}",
            event="PERFORMANCE_METRIC",
            metric=metric_name,
            value=value,
            unit=unit,
            **kwargs
        )


def set_correlation_id(correlation_id: str):
    """Set correlation ID for current context"""
    correlation_id_var.set(correlation_id)


def get_correlation_id() -> str:
    """Get current correlation ID"""
    return correlation_id_var.get() or str(uuid.uuid4())[:8]


def create_logger(
    name: str,
    category: LogCategory,
    log_dir: Optional[Path] = None,
) -> StructuredLogger:
    """
    Create structured logger for agent or service
    
    Args:
        name: Agent/service name (e.g., "CFO", "Treasurer")
        category: Log category
        log_dir: Optional log directory (defaults to logs/)
    
    Returns: StructuredLogger instance
    """
    if log_dir is None:
        log_dir = Path(__file__).resolve().parents[3] / "logs"
    
    log_file = log_dir / f"{name.lower()}.jsonl"
    
    return StructuredLogger(
        name=name,
        category=category,
        log_file=log_file,
        console_output=True,
    )

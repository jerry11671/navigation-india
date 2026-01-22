"""
Robust logging configuration for all agents.

Supports JSON-formatted logs for production and colored text for development.
Includes timestamps and service names.
"""

import os
import sys
import uuid
from typing import Optional, Dict, Any

try:
    from contextvars import ContextVar
    _request_id: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
except ImportError:
    # Fallback for older Python versions
    from contextvars import contextvar
    _request_id = contextvar('request_id', default=None)

# Import logger - use loguru if available, otherwise standard logging
try:
    from loguru import logger as _loguru_logger
    _use_loguru = True
except ImportError:
    # Fallback to standard logging if loguru is not available
    import logging
    _loguru_logger = None
    _use_loguru = False
    logger = logging.getLogger(__name__)
else:
    logger = _loguru_logger


def setup_logger(
    service_name: Optional[str] = None,
    log_level: Optional[str] = None,
    json_format: Optional[bool] = None
) -> None:
    """
    Configure the logger for the service.
    
    Args:
        service_name: Name of the service (defaults to SERVICE_NAME env var)
        log_level: Logging level (defaults to LOG_LEVEL env var or 'INFO')
        json_format: Whether to use JSON format (defaults to JSON_LOGS env var or False)
    """
    global logger
    
    # Get configuration from environment or parameters
    service_name = service_name or os.getenv("SERVICE_NAME", "unknown-service")
    log_level = log_level or os.getenv("LOG_LEVEL", "INFO")
    
    # Determine if we should use JSON format
    if json_format is None:
        json_format = os.getenv("JSON_LOGS", "false").lower() == "true"
    
    # Configure based on whether loguru is available
    if _use_loguru and _loguru_logger is not None:
        # Remove default handler if using loguru
        if hasattr(_loguru_logger, "remove"):
            _loguru_logger.remove()
        
        # Configure log format
        if json_format:
            # JSON format for production (structured logging with request_id)
            log_format = (
                '{{"timestamp": "{time:YYYY-MM-DD HH:mm:ss.SSS}", '
                '"level": "{level}", '
                '"service": "{extra[service_name]}", '
                '"request_id": "{extra[request_id]}", '
                '"message": "{message}", '
                '"module": "{module}", '
                '"function": "{function}", '
                '"line": {line}}}'
            )
        else:
            # Colored text format for development
            log_format = (
                "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
                "<level>{level: <8}</level> | "
                "<cyan>{extra[service_name]}</cyan> | "
                "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                "<level>{message}</level>"
            )
        
        # Add handler
        _loguru_logger.add(
            sys.stdout,
            format=log_format,
            level=log_level,
            colorize=not json_format,
            serialize=json_format,
        )
        # Bind service name and request_id to all logs
        def add_request_id(record):
            """Add request_id to log record."""
            record["extra"]["request_id"] = _request_id.get() or "no-request-id"
        
        logger = _loguru_logger.patch(add_request_id)
        logger.configure(extra={"service_name": service_name, "request_id": None})
    else:
        # Fallback to standard logging
        import logging
        logging.basicConfig(
            level=getattr(logging, log_level.upper(), logging.INFO),
            format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        logger = logging.getLogger(service_name)
        logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    logger.info(f"{service_name} logger initialized")


# Initialize logger on import
setup_logger()


def get_request_id() -> Optional[str]:
    """Get current request_id from context."""
    return _request_id.get()


def set_request_id(request_id: Optional[str]):
    """Set request_id in context."""
    _request_id.set(request_id)


def generate_request_id() -> str:
    """Generate a new request_id (Correlation ID)."""
    return str(uuid.uuid4())


class LoguruLoggerAdapter:
    """Loguru logger adapter implementing ILogger interface with request_id support."""
    
    def __init__(self, service_name: str = "unknown"):
        """Initialize logger adapter."""
        self.service_name = service_name
        try:
            from loguru import logger as loguru_logger
            self.logger = loguru_logger
        except ImportError:
            import logging
            self.logger = logging.getLogger(service_name)
    
    def _get_request_id(self) -> str:
        """Get request_id from context or generate new one."""
        return get_request_id() or "no-request-id"
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message with request_id."""
        request_id = self._get_request_id()
        if hasattr(self.logger, "bind"):
            self.logger.bind(request_id=request_id).info(f"[{self.service_name}] {message}", **kwargs)
        else:
            self.logger.info(f"[{self.service_name}] [{request_id}] {message}", **kwargs)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message with request_id."""
        request_id = self._get_request_id()
        if hasattr(self.logger, "bind"):
            self.logger.bind(request_id=request_id).warning(f"[{self.service_name}] {message}", **kwargs)
        else:
            self.logger.warning(f"[{self.service_name}] [{request_id}] {message}", **kwargs)
    
    def error(self, message: str, **kwargs) -> None:
        """Log error message with request_id."""
        request_id = self._get_request_id()
        if hasattr(self.logger, "bind"):
            self.logger.bind(request_id=request_id).error(f"[{self.service_name}] {message}", **kwargs)
        else:
            self.logger.error(f"[{self.service_name}] [{request_id}] {message}", **kwargs)
    
    def critical(self, message: str, **kwargs) -> None:
        """Log critical message with request_id."""
        request_id = self._get_request_id()
        if hasattr(self.logger, "bind"):
            self.logger.bind(request_id=request_id).critical(f"[{self.service_name}] {message}", **kwargs)
        else:
            self.logger.critical(f"[{self.service_name}] [{request_id}] {message}", **kwargs)
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message with request_id."""
        request_id = self._get_request_id()
        if hasattr(self.logger, "bind"):
            self.logger.bind(request_id=request_id).debug(f"[{self.service_name}] {message}", **kwargs)
        else:
            self.logger.debug(f"[{self.service_name}] [{request_id}] {message}", **kwargs)


def log_bau_break(
    error_code: str,
    message: str,
    service: Optional[str] = None,
    dependency: Optional[str] = None,
    trace_id: Optional[str] = None,
) -> None:
    if trace_id is None:
        trace_id = generate_request_id()
    try:
        logger.bind(
            event_type="BAU_BREAK",
            error_code=error_code,
            service=service,
            dependency=dependency,
            trace_id=trace_id,
        ).critical(message)
    except Exception:
        logger.critical(f"BAU_BREAK {error_code} {service} {dependency} {trace_id}: {message}")


def log_handoff_success(source_service: str, target_service: str, trace_id: Optional[str] = None) -> None:
    if trace_id is None:
        trace_id = generate_request_id()
    try:
        logger.bind(
            event_type="HANDOFF_SUCCESS",
            source_service=source_service,
            target_service=target_service,
            trace_id=trace_id,
        ).info(f"Handoff success: {source_service} -> {target_service}")
    except Exception:
        logger.info(f"HANDOFF_SUCCESS {source_service}->{target_service} {trace_id}")

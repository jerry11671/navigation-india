"""Standardized Exceptions - Consolidate all business exceptions."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from fastapi import HTTPException, status


def build_error_envelope(
    *,
    request_id: str,
    code: str,
    message: str,
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "request_id": request_id,
        },
    }


def sanitize_pydantic_validation_errors(errors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    sanitized: List[Dict[str, Any]] = []
    for err in errors:
        loc = err.get("loc")
        if isinstance(loc, (list, tuple)):
            field = ".".join([str(p) for p in loc])
        else:
            field = str(loc) if loc is not None else "unknown"
        sanitized.append(
            {
                "field": field,
                "message": str(err.get("msg") or "Invalid value"),
                "type": str(err.get("type") or "validation_error"),
            }
        )
    return sanitized


class NavigateException(Exception):
    """Base exception for Navigate system."""
    
    def __init__(
        self,
        message: str,
        error_code: str,
        http_status: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize exception.
        
        Args:
            message: Human-readable error message
            error_code: Machine-readable error code
            http_status: HTTP status code
            details: Additional error details
        """
        self.message = message
        self.error_code = error_code
        self.http_status = http_status
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for JSON response."""
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details
        }
    
    def to_http_exception(self) -> HTTPException:
        """Convert to FastAPI HTTPException."""
        return HTTPException(
            status_code=self.http_status,
            detail=self.to_dict()
        )


class ServiceUnreachable(NavigateException):
    def __init__(self, message: str, service: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="SERVICE_UNREACHABLE",
            http_status=status.HTTP_503_SERVICE_UNAVAILABLE,
            details={"service": service, **(details or {})},
        )


class AuthenticationError(NavigateException):
    def __init__(self, message: str = "Authentication failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_FAILED",
            http_status=status.HTTP_401_UNAUTHORIZED,
            details=details,
        )


class AuthorizationError(NavigateException):
    def __init__(self, message: str = "Not permitted", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="FORBIDDEN",
            http_status=status.HTTP_403_FORBIDDEN,
            details=details,
        )


class AgentOperationFailed(NavigateException):
    def __init__(self, message: str, agent: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="AGENT_OPERATION_FAILED",
            http_status=status.HTTP_400_BAD_REQUEST,
            details={"agent": agent, **(details or {})},
        )


class ResourceNotFound(NavigateException):
    def __init__(self, message: str, resource: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="RESOURCE_NOT_FOUND",
            http_status=status.HTTP_404_NOT_FOUND,
            details={"resource": resource, **(details or {})},
        )


class BusinessRuleViolation(NavigateException):
    """Business rule violation (400 Bad Request)."""
    
    def __init__(self, message: str, rule_name: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize business rule violation.
        
        Args:
            message: Human-readable error message
            rule_name: Name of violated business rule
            details: Additional error details
        """
        super().__init__(
            message=message,
            error_code="BUSINESS_RULE_VIOLATION",
            http_status=status.HTTP_400_BAD_REQUEST,
            details={"rule_name": rule_name, **(details or {})}
        )


class ComplianceError(NavigateException):
    """Compliance-related error (403 Forbidden)."""
    
    def __init__(self, message: str, compliance_type: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize compliance error.
        
        Args:
            message: Human-readable error message
            compliance_type: Type of compliance violation
            details: Additional error details
        """
        super().__init__(
            message=message,
            error_code="COMPLIANCE_ERROR",
            http_status=status.HTTP_403_FORBIDDEN,
            details={"compliance_type": compliance_type, **(details or {})}
        )


class RadiusError(NavigateException):
    """Geospatial radius violation (403 Forbidden)."""
    
    def __init__(
        self,
        message: str,
        distance_km: float,
        limit_km: float,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize radius error.
        
        Args:
            message: Human-readable error message
            distance_km: Actual distance in kilometers
            limit_km: Maximum allowed distance
            details: Additional error details
        """
        super().__init__(
            message=message,
            error_code="RADIUS_VIOLATION",
            http_status=status.HTTP_403_FORBIDDEN,
            details={
                "distance_km": distance_km,
                "limit_km": limit_km,
                **(details or {})
            }
        )


class MapsError(NavigateException):
    """Maps/routing error (502 Bad Gateway)."""
    
    def __init__(self, message: str, service: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize maps error.
        
        Args:
            message: Human-readable error message
            service: Maps service name (OSRM, Valhalla, etc.)
            details: Additional error details
        """
        super().__init__(
            message=message,
            error_code="MAPS_ERROR",
            http_status=status.HTTP_502_BAD_GATEWAY,
            details={"service": service, **(details or {})}
        )


class ResourceContentionError(NavigateException):
    """Resource contention error (409 Conflict)."""
    
    def __init__(self, message: str, resource: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize resource contention error.
        
        Args:
            message: Human-readable error message
            resource: Resource identifier (ride_id, driver_id, etc.)
            details: Additional error details
        """
        super().__init__(
            message=message,
            error_code="RESOURCE_CONTENTION",
            http_status=status.HTTP_409_CONFLICT,
            details={"resource": resource, **(details or {})}
        )


class ValidationError(NavigateException):
    """Validation error (422 Unprocessable Entity)."""
    
    def __init__(self, message: str, field: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize validation error.
        
        Args:
            message: Human-readable error message
            field: Field name that failed validation
            details: Additional error details
        """
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            http_status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"field": field, **(details or {})}
        )

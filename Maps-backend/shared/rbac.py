"""
RBAC (Role-Based Access Control) utilities for Gateway.

Defines roles and permissions for admin users.
"""

from typing import Dict, List, Optional, Set
from enum import Enum
import jwt
import os


class AdminRole(str, Enum):
    """Admin role levels."""
    ADMIN_1 = "admin-1"  # Document validation only
    ADMIN_2 = "admin-2"  # Viewer access to dashboards
    ADMIN_3 = "admin-3"  # Editor access to dashboards + full access


# Role permissions mapping
ROLE_PERMISSIONS: Dict[AdminRole, Dict[str, bool]] = {
    AdminRole.ADMIN_1: {
        "document_validation": True,
        "grafana_access": False,
        "offers_access": False,
        "vehicle_config_access": False,
        "swagger_nav_offers": False,
        "swagger_nav_vehicle_config": False,
    },
    AdminRole.ADMIN_2: {
        "document_validation": True,
        "grafana_access": True,  # Viewer
        "offers_access": True,  # Read-only
        "vehicle_config_access": True,  # Read-only
        "swagger_nav_offers": True,
        "swagger_nav_vehicle_config": True,
    },
    AdminRole.ADMIN_3: {
        "document_validation": True,
        "grafana_access": True,  # Editor
        "offers_access": True,  # Full access
        "vehicle_config_access": True,  # Full access
        "swagger_nav_offers": True,
        "swagger_nav_vehicle_config": True,
    },
}

# Grafana role mapping
GRAFANA_ROLES: Dict[AdminRole, str] = {
    AdminRole.ADMIN_1: "None",  # No access
    AdminRole.ADMIN_2: "Viewer",
    AdminRole.ADMIN_3: "Editor",
}


def extract_role_from_jwt(token: str) -> Optional[AdminRole]:
    """
    Extract admin role from JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        AdminRole or None if invalid
    """
    try:
        # Decode without verification first to get the role
        # In production, verify with secret key
        secret = os.getenv("NAVIGATE_JWT_SECRET") or os.getenv("JWT_SECRET") or "default_jwt_secret_change_in_production"
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
        
        role_str = decoded.get("role") or decoded.get("roles", [])
        
        # Handle list of roles (take first)
        if isinstance(role_str, list):
            role_str = role_str[0] if role_str else None
        
        if not role_str:
            return None
        
        # Normalize role string
        role_str = role_str.lower().replace("_", "-")
        
        # Map to AdminRole
        for role in AdminRole:
            if role.value == role_str:
                return role
        
        return None
    except Exception as e:
        return None


def has_permission(role: Optional[AdminRole], permission: str) -> bool:
    """
    Check if role has permission.
    
    Args:
        role: AdminRole or None
        permission: Permission name
        
    Returns:
        True if role has permission
    """
    if not role:
        return False
    
    return ROLE_PERMISSIONS.get(role, {}).get(permission, False)


def get_grafana_role(role: Optional[AdminRole]) -> str:
    """
    Get Grafana role for admin role.
    
    Args:
        role: AdminRole or None
        
    Returns:
        Grafana role string
    """
    if not role:
        return "None"
    
    return GRAFANA_ROLES.get(role, "None")


def get_allowed_dashboards(role: Optional[AdminRole]) -> List[str]:
    """
    Get list of allowed dashboard names for role.
    
    Args:
        role: AdminRole or None
        
    Returns:
        List of dashboard names
    """
    if not role:
        return []
    
    dashboards = []
    
    if has_permission(role, "grafana_access"):
        dashboards.append("grafana")
    
    if has_permission(role, "offers_access"):
        dashboards.append("offers")
    
    if has_permission(role, "vehicle_config_access"):
        dashboards.append("vehicle-config")
    
    return dashboards

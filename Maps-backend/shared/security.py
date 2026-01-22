"""
Security module for service-to-service authentication.

Provides decorators and utilities for verifying identity in internal
service-to-service communications using PSK (Pre-Shared Key) or JWT.
"""

import os
import json
import hmac
import hashlib
import base64
from functools import wraps
from typing import Optional, Callable, Any, Dict
from datetime import datetime, timedelta

try:
    import jwt
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False

from fastapi import Request, HTTPException, status
from shared.logger import logger


# Configuration
PSK_HEADER = "X-Navigate-Identity"
JWT_HEADER = "Authorization"
PSK_SECRET = os.getenv("NAVIGATE_PSK", "default_psk_change_in_production")
JWT_SECRET = os.getenv("NAVIGATE_JWT_SECRET", "default_jwt_secret_change_in_production")
JWT_ALGORITHM = "HS256"


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sign_hmac_payload(payload: Dict[str, Any], secret: Optional[str] = None) -> str:
    secret = secret or PSK_SECRET
    message = _canonical_json(payload).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_hmac_signature(payload: Dict[str, Any], signature: str, secret: Optional[str] = None) -> bool:
    secret = secret or PSK_SECRET
    expected = sign_hmac_payload(payload, secret=secret)
    return hmac.compare_digest(expected, str(signature or ""))


def generate_psk_token(service_name: str, secret: Optional[str] = None) -> str:
    """
    Generate a PSK token for a service.
    
    Args:
        service_name: Name of the service
        secret: PSK secret (defaults to NAVIGATE_PSK env var)
        
    Returns:
        Base64-encoded HMAC token
    """
    secret = secret or PSK_SECRET
    timestamp = str(int(datetime.utcnow().timestamp()))
    message = f"{service_name}:{timestamp}"
    
    # Generate HMAC-SHA256
    signature = hmac.new(
        secret.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256
    ).digest()
    
    # Encode as base64
    token = base64.b64encode(f"{message}:{signature.hex()}".encode()).decode()
    return token


def verify_psk_token(token: str, secret: Optional[str] = None) -> tuple[bool, Optional[str]]:
    """
    Verify a PSK token.
    
    Args:
        token: Base64-encoded token
        secret: PSK secret (defaults to NAVIGATE_PSK env var)
        
    Returns:
        Tuple of (is_valid, service_name)
    """
    secret = secret or PSK_SECRET
    
    try:
        # Decode base64
        decoded = base64.b64decode(token.encode()).decode()
        parts = decoded.split(':')
        
        if len(parts) < 3:
            return False, None
        
        service_name = parts[0]
        timestamp = parts[1]
        received_signature = parts[2]
        
        # Verify timestamp is recent (within 5 minutes)
        try:
            token_time = datetime.fromtimestamp(int(timestamp))
            if datetime.utcnow() - token_time > timedelta(minutes=5):
                logger.warning(f"PSK token expired for service: {service_name}")
                return False, None
        except (ValueError, OSError):
            return False, None
        
        # Recompute signature
        message = f"{service_name}:{timestamp}"
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        # Constant-time comparison
        if not hmac.compare_digest(expected_signature, received_signature):
            logger.warning(f"PSK token signature mismatch for service: {service_name}")
            return False, None
        
        return True, service_name
        
    except Exception as e:
        logger.error(f"Error verifying PSK token: {e}")
        return False, None


def generate_jwt_token(service_name: str, secret: Optional[str] = None, expires_in: int = 3600) -> str:
    """
    Generate a JWT token for a service.
    
    Args:
        service_name: Name of the service
        secret: JWT secret (defaults to NAVIGATE_JWT_SECRET env var)
        expires_in: Token expiration time in seconds
        
    Returns:
        JWT token string
    """
    if not JWT_AVAILABLE:
        raise RuntimeError("PyJWT not installed. Install with: pip install PyJWT")
    
    secret = secret or JWT_SECRET
    
    payload = {
        "service": service_name,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(seconds=expires_in)
    }
    
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def verify_jwt_token(token: str, secret: Optional[str] = None) -> tuple[bool, Optional[str]]:
    """
    Verify a JWT token.
    
    Args:
        token: JWT token string
        secret: JWT secret (defaults to NAVIGATE_JWT_SECRET env var)
        
    Returns:
        Tuple of (is_valid, service_name)
    """
    if not JWT_AVAILABLE:
        logger.warning("JWT verification requested but PyJWT not available")
        return False, None
    
    secret = secret or JWT_SECRET
    
    try:
        # Remove "Bearer " prefix if present
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = jwt.decode(token, secret, algorithms=[JWT_ALGORITHM])
        service_name = payload.get("service")
        
        if not service_name:
            return False, None
        
        return True, service_name
        
    except jwt.ExpiredSignatureError:
        logger.warning("JWT token expired")
        return False, None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid JWT token: {e}")
        return False, None
    except Exception as e:
        logger.error(f"Error verifying JWT token: {e}")
        return False, None


def verify_identity(
    request: Request,
    allow_psk: bool = True,
    allow_jwt: bool = True
) -> tuple[bool, Optional[str]]:
    """
    Verify service identity from request headers.
    
    Checks both PSK (X-Navigate-Identity) and JWT (Authorization) headers.
    
    Args:
        request: FastAPI request object
        allow_psk: Whether to allow PSK authentication
        allow_jwt: Whether to allow JWT authentication
        
    Returns:
        Tuple of (is_valid, service_name)
    """
    # Try PSK first
    if allow_psk:
        psk_token = request.headers.get(PSK_HEADER)
        if psk_token:
            is_valid, service_name = verify_psk_token(psk_token)
            if is_valid:
                return True, service_name
    
    # Try JWT
    if allow_jwt:
        auth_header = request.headers.get(JWT_HEADER)
        if auth_header:
            is_valid, service_name = verify_jwt_token(auth_header)
            if is_valid:
                return True, service_name
    
    return False, None


def verify_identity_decorator(
    allow_psk: bool = True,
    allow_jwt: bool = True
) -> Callable:
    """
    Decorator to verify service identity for FastAPI endpoints.
    
    Usage:
        @app.post("/internal/endpoint")
        @verify_identity_decorator()
        async def internal_endpoint(request: Request):
            ...
    
    Args:
        allow_psk: Whether to allow PSK authentication
        allow_jwt: Whether to allow JWT authentication
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Find Request object in args or kwargs
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                request = kwargs.get('request')
            
            if not request:
                logger.error("verify_identity_decorator: Request object not found")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Internal server error"
                )
            
            # Verify identity
            is_valid, service_name = verify_identity(request, allow_psk, allow_jwt)
            
            if not is_valid:
                logger.warning(f"Unauthorized access attempt from {request.client.host}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or missing identity token"
                )
            
            logger.debug(f"Authenticated request from service: {service_name}")
            
            # Add service_name to request state for use in endpoint
            request.state.authenticated_service = service_name
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


# Alias for convenience - use verify_identity_decorator for the decorator
# and verify_identity() for the function


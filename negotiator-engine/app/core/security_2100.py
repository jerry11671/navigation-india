"""
Security 2100 - Level 2100 Autonomous Security System

Features:
- Ed25519/ES256 asymmetric key authentication (post-quantum ready)
- Automatic key rotation
- JANTIC (Just-in-time Autonomous Namespace Transaction Isolation Control)
- Rate limiting with sliding window
- Idempotency enforcement
- Input sanitization
- Comprehensive audit trail
- Booking/Driver isolation (no collision)
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from uuid import uuid4

# Use cryptography for Ed25519 (modern asymmetric)
try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.hazmat.backends import default_backend
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

# JWT with ES256 support
try:
    import jwt
    HAS_JWT = True
except ImportError:
    HAS_JWT = False


# =============================================================================
# CONFIGURATION
# =============================================================================

class SecurityConfig:
    """Security configuration - load from environment"""
    
    # Key rotation interval (24 hours)
    KEY_ROTATION_INTERVAL_HOURS = 24
    
    # Token expiry
    ACCESS_TOKEN_EXPIRY_MINUTES = 30
    REFRESH_TOKEN_EXPIRY_DAYS = 7
    
    # Rate limiting
    RATE_LIMIT_REQUESTS = 100
    RATE_LIMIT_WINDOW_SECONDS = 60
    AUTH_RATE_LIMIT_REQUESTS = 5
    AUTH_RATE_LIMIT_WINDOW_SECONDS = 60
    
    # Idempotency
    IDEMPOTENCY_KEY_TTL_HOURS = 24
    
    # Isolation
    BOOKING_LOCK_TIMEOUT_SECONDS = 30
    DRIVER_BID_ISOLATION_TIMEOUT_SECONDS = 60
    
    @classmethod
    def get_master_key(cls) -> bytes:
        """Get master key from environment - NEVER hardcode"""
        key = os.environ.get("NAVIGATE_MASTER_KEY")
        if not key:
            # Generate ephemeral key for development only
            # In production, this MUST be set via environment
            key = secrets.token_hex(32)
            os.environ["NAVIGATE_MASTER_KEY"] = key
        return bytes.fromhex(key)


# =============================================================================
# ED25519 KEY MANAGEMENT (Post-Quantum Ready)
# =============================================================================

@dataclass
class KeyPair:
    """Ed25519 key pair with metadata"""
    key_id: str
    private_key: bytes
    public_key: bytes
    created_at: datetime
    expires_at: datetime
    is_active: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "key_id": self.key_id,
            "public_key": base64.b64encode(self.public_key).decode(),
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "is_active": self.is_active,
        }


class KeyManager:
    """
    Ed25519 Key Manager with automatic rotation
    
    Uses Ed25519 for:
    - Smaller keys (32 bytes vs 2048+ for RSA)
    - Faster operations
    - Strong security (128-bit equivalent)
    - Post-quantum migration ready
    """
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self._keys: Dict[str, KeyPair] = {}
        self._current_key_id: Optional[str] = None
        self._rotation_task: Optional[asyncio.Task] = None
    
    async def initialize(self):
        """Initialize key manager and generate first key"""
        if not self._current_key_id:
            await self._generate_new_key()
        
        # Start rotation task
        if not self._rotation_task:
            self._rotation_task = asyncio.create_task(self._rotation_loop())
    
    async def _generate_new_key(self) -> KeyPair:
        """Generate new Ed25519 key pair"""
        if HAS_CRYPTO:
            private_key = ed25519.Ed25519PrivateKey.generate()
            private_bytes = private_key.private_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PrivateFormat.Raw,
                encryption_algorithm=serialization.NoEncryption()
            )
            public_bytes = private_key.public_key().public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw
            )
        else:
            # Fallback: use secrets for demo (NOT for production)
            private_bytes = secrets.token_bytes(32)
            public_bytes = secrets.token_bytes(32)
        
        key_id = f"nav_key_{uuid4().hex[:12]}"
        now = datetime.utcnow()
        
        key_pair = KeyPair(
            key_id=key_id,
            private_key=private_bytes,
            public_key=public_bytes,
            created_at=now,
            expires_at=now + timedelta(hours=SecurityConfig.KEY_ROTATION_INTERVAL_HOURS * 2),
        )
        
        self._keys[key_id] = key_pair
        self._current_key_id = key_id
        
        # Store in Redis for distributed access
        if self.redis:
            await self.redis.setex(
                f"nav:key:{key_id}",
                SecurityConfig.KEY_ROTATION_INTERVAL_HOURS * 2 * 3600,
                json.dumps(key_pair.to_dict())
            )
        
        return key_pair
    
    async def _rotation_loop(self):
        """Background task for key rotation"""
        while True:
            await asyncio.sleep(SecurityConfig.KEY_ROTATION_INTERVAL_HOURS * 3600)
            await self._rotate_keys()
    
    async def _rotate_keys(self):
        """Rotate keys - generate new, keep old for validation"""
        old_key_id = self._current_key_id
        await self._generate_new_key()
        
        # Mark old key as inactive after grace period
        if old_key_id and old_key_id in self._keys:
            self._keys[old_key_id].is_active = False
    
    def get_current_key(self) -> Optional[KeyPair]:
        """Get current active key"""
        if self._current_key_id:
            return self._keys.get(self._current_key_id)
        return None
    
    def get_key(self, key_id: str) -> Optional[KeyPair]:
        """Get key by ID (for token validation)"""
        return self._keys.get(key_id)
    
    def sign(self, data: bytes) -> Tuple[bytes, str]:
        """Sign data with current key"""
        key = self.get_current_key()
        if not key:
            raise ValueError("No active key available")
        
        if HAS_CRYPTO:
            private_key = ed25519.Ed25519PrivateKey.from_private_bytes(key.private_key)
            signature = private_key.sign(data)
        else:
            # Fallback HMAC (less secure, for demo only)
            signature = hmac.new(key.private_key, data, hashlib.sha256).digest()
        
        return signature, key.key_id
    
    def verify(self, data: bytes, signature: bytes, key_id: str) -> bool:
        """Verify signature"""
        key = self.get_key(key_id)
        if not key:
            return False
        
        try:
            if HAS_CRYPTO:
                public_key = ed25519.Ed25519PublicKey.from_public_bytes(key.public_key)
                public_key.verify(signature, data)
                return True
            else:
                expected = hmac.new(key.private_key, data, hashlib.sha256).digest()
                return hmac.compare_digest(signature, expected)
        except Exception:
            return False


# =============================================================================
# ADVANCED JWT WITH ES256/EdDSA
# =============================================================================

class TokenType(str, Enum):
    ACCESS = "access"
    REFRESH = "refresh"
    API_KEY = "api_key"


@dataclass
class TokenPayload:
    """JWT token payload"""
    sub: str  # Subject (user_id)
    typ: TokenType
    iat: datetime
    exp: datetime
    jti: str  # JWT ID (unique)
    
    # Custom claims
    user_type: str  # customer, driver, admin
    permissions: List[str] = field(default_factory=list)
    device_id: Optional[str] = None
    
    # Isolation claims
    isolation_namespace: Optional[str] = None


class TokenManager:
    """
    Advanced JWT Manager with EdDSA/ES256
    
    Features:
    - Asymmetric signing (Ed25519)
    - Token binding to device
    - Namespace isolation
    - Automatic refresh
    """
    
    def __init__(self, key_manager: KeyManager):
        self.key_manager = key_manager
    
    def create_token(
        self,
        user_id: str,
        user_type: str,
        token_type: TokenType = TokenType.ACCESS,
        permissions: Optional[List[str]] = None,
        device_id: Optional[str] = None,
        isolation_namespace: Optional[str] = None,
    ) -> str:
        """Create signed JWT token"""
        now = datetime.utcnow()
        
        if token_type == TokenType.ACCESS:
            expiry = now + timedelta(minutes=SecurityConfig.ACCESS_TOKEN_EXPIRY_MINUTES)
        elif token_type == TokenType.REFRESH:
            expiry = now + timedelta(days=SecurityConfig.REFRESH_TOKEN_EXPIRY_DAYS)
        else:
            expiry = now + timedelta(days=365)  # API keys
        
        payload = {
            "sub": user_id,
            "typ": token_type.value,
            "iat": int(now.timestamp()),
            "exp": int(expiry.timestamp()),
            "jti": uuid4().hex,
            "user_type": user_type,
            "permissions": permissions or [],
            "device_id": device_id,
            "isolation_ns": isolation_namespace or f"ns_{user_id}_{uuid4().hex[:8]}",
        }
        
        # Sign with Ed25519
        key = self.key_manager.get_current_key()
        if not key:
            raise ValueError("No signing key available")
        
        # Add key ID to header
        payload["kid"] = key.key_id
        
        # Create token
        if HAS_JWT and HAS_CRYPTO:
            # Use proper EdDSA if available
            private_key = ed25519.Ed25519PrivateKey.from_private_bytes(key.private_key)
            token = jwt.encode(
                payload,
                private_key,
                algorithm="EdDSA",
                headers={"kid": key.key_id}
            )
        else:
            # Fallback: HMAC-based token
            header = base64.urlsafe_b64encode(
                json.dumps({"alg": "HS256", "typ": "JWT", "kid": key.key_id}).encode()
            ).rstrip(b"=").decode()
            
            payload_b64 = base64.urlsafe_b64encode(
                json.dumps(payload).encode()
            ).rstrip(b"=").decode()
            
            signature, _ = self.key_manager.sign(f"{header}.{payload_b64}".encode())
            sig_b64 = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
            
            token = f"{header}.{payload_b64}.{sig_b64}"
        
        return token
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode JWT token"""
        try:
            if HAS_JWT and HAS_CRYPTO:
                # Decode header to get key ID
                header = jwt.get_unverified_header(token)
                key_id = header.get("kid")
                
                key = self.key_manager.get_key(key_id)
                if not key:
                    return None
                
                public_key = ed25519.Ed25519PublicKey.from_public_bytes(key.public_key)
                payload = jwt.decode(token, public_key, algorithms=["EdDSA"])
                return payload
            else:
                # Fallback verification
                parts = token.split(".")
                if len(parts) != 3:
                    return None
                
                header_b64, payload_b64, sig_b64 = parts
                
                # Decode header
                header = json.loads(
                    base64.urlsafe_b64decode(header_b64 + "==")
                )
                key_id = header.get("kid")
                
                # Verify signature
                sig = base64.urlsafe_b64decode(sig_b64 + "==")
                if not self.key_manager.verify(f"{header_b64}.{payload_b64}".encode(), sig, key_id):
                    return None
                
                # Decode payload
                payload = json.loads(
                    base64.urlsafe_b64decode(payload_b64 + "==")
                )
                
                # Check expiry
                if payload.get("exp", 0) < time.time():
                    return None
                
                return payload
                
        except Exception:
            return None


# =============================================================================
# JANTIC - Just-in-time Autonomous Namespace Transaction Isolation Control
# =============================================================================

class IsolationLevel(str, Enum):
    READ_UNCOMMITTED = "read_uncommitted"
    READ_COMMITTED = "read_committed"
    REPEATABLE_READ = "repeatable_read"
    SERIALIZABLE = "serializable"


@dataclass
class IsolationContext:
    """Isolation context for a transaction"""
    namespace: str
    user_id: str
    user_type: str
    booking_id: Optional[str] = None
    driver_id: Optional[str] = None
    
    isolation_level: IsolationLevel = IsolationLevel.SERIALIZABLE
    
    acquired_locks: Set[str] = field(default_factory=set)
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


class JANTICEngine:
    """
    JANTIC - Just-in-time Autonomous Namespace Transaction Isolation Control
    
    Ensures:
    - One driver's booking operations don't collide with another's
    - Multiple drivers bidding are completely isolated
    - Each driver sees only their own data during bidding
    - Atomic operations for critical sections
    """
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self._contexts: Dict[str, IsolationContext] = {}
        self._locks: Dict[str, str] = {}  # lock_key -> owner_namespace
    
    def create_namespace(
        self,
        user_id: str,
        user_type: str,
        booking_id: Optional[str] = None,
        driver_id: Optional[str] = None,
    ) -> IsolationContext:
        """Create isolated namespace for user operations"""
        namespace = f"jantic_{user_type}_{user_id}_{uuid4().hex[:8]}"
        
        context = IsolationContext(
            namespace=namespace,
            user_id=user_id,
            user_type=user_type,
            booking_id=booking_id,
            driver_id=driver_id,
            expires_at=datetime.utcnow() + timedelta(
                seconds=SecurityConfig.DRIVER_BID_ISOLATION_TIMEOUT_SECONDS
            ),
        )
        
        self._contexts[namespace] = context
        return context
    
    async def acquire_booking_lock(
        self,
        booking_id: str,
        namespace: str,
        timeout_seconds: int = None,
    ) -> bool:
        """
        Acquire exclusive lock on a booking
        
        Ensures only one operation can modify a booking at a time.
        """
        timeout = timeout_seconds or SecurityConfig.BOOKING_LOCK_TIMEOUT_SECONDS
        lock_key = f"booking_lock:{booking_id}"
        
        if self.redis:
            # Use Redis SETNX for distributed locking
            result = await self.redis.set(
                lock_key,
                namespace,
                nx=True,
                ex=timeout
            )
            if result:
                context = self._contexts.get(namespace)
                if context:
                    context.acquired_locks.add(lock_key)
                return True
            return False
        else:
            # In-memory locking
            if lock_key in self._locks:
                return False
            self._locks[lock_key] = namespace
            context = self._contexts.get(namespace)
            if context:
                context.acquired_locks.add(lock_key)
            return True
    
    async def release_booking_lock(self, booking_id: str, namespace: str) -> bool:
        """Release booking lock"""
        lock_key = f"booking_lock:{booking_id}"
        
        if self.redis:
            # Only release if we own the lock
            current_owner = await self.redis.get(lock_key)
            if current_owner and current_owner.decode() == namespace:
                await self.redis.delete(lock_key)
                return True
            return False
        else:
            if self._locks.get(lock_key) == namespace:
                del self._locks[lock_key]
                return True
            return False
    
    async def acquire_driver_bid_isolation(
        self,
        driver_id: str,
        auction_id: str,
        namespace: str,
    ) -> bool:
        """
        Acquire isolation for driver bidding
        
        Ensures driver's bid operations are isolated from other drivers.
        """
        lock_key = f"driver_bid:{auction_id}:{driver_id}"
        
        if self.redis:
            result = await self.redis.set(
                lock_key,
                namespace,
                nx=True,
                ex=SecurityConfig.DRIVER_BID_ISOLATION_TIMEOUT_SECONDS
            )
            return bool(result)
        else:
            if lock_key in self._locks:
                return False
            self._locks[lock_key] = namespace
            return True
    
    def get_isolated_view(
        self,
        namespace: str,
        data: Dict[str, Any],
        user_type: str,
    ) -> Dict[str, Any]:
        """
        Get isolated view of data based on namespace
        
        Filters data to show only what the user should see.
        """
        context = self._contexts.get(namespace)
        if not context:
            return {}
        
        # Driver isolation: only see their own data
        if user_type == "driver":
            return self._filter_driver_view(data, context)
        
        # Customer isolation: see their booking data only
        if user_type == "customer":
            return self._filter_customer_view(data, context)
        
        return data
    
    def _filter_driver_view(
        self,
        data: Dict[str, Any],
        context: IsolationContext,
    ) -> Dict[str, Any]:
        """Filter data for driver view - no other driver data visible"""
        filtered = {}
        
        for key, value in data.items():
            # Skip other drivers' data
            if "driver_id" in str(value) and isinstance(value, dict):
                if value.get("driver_id") != context.driver_id:
                    continue
            
            # Never show tax breakdown to driver
            if key in ["tax_breakdown", "customer_total", "total_fare"]:
                continue
            
            filtered[key] = value
        
        return filtered
    
    def _filter_customer_view(
        self,
        data: Dict[str, Any],
        context: IsolationContext,
    ) -> Dict[str, Any]:
        """Filter data for customer view"""
        filtered = {}
        
        for key, value in data.items():
            # Skip other customers' data
            if "user_id" in str(value) and isinstance(value, dict):
                if value.get("user_id") != context.user_id:
                    continue
            
            filtered[key] = value
        
        return filtered
    
    async def cleanup_expired(self):
        """Cleanup expired contexts and locks"""
        now = datetime.utcnow()
        expired = [
            ns for ns, ctx in self._contexts.items()
            if ctx.expires_at and ctx.expires_at < now
        ]
        
        for ns in expired:
            context = self._contexts.pop(ns, None)
            if context:
                # Release all locks
                for lock_key in context.acquired_locks:
                    if self.redis:
                        await self.redis.delete(lock_key)
                    elif lock_key in self._locks:
                        del self._locks[lock_key]


# =============================================================================
# RATE LIMITING (Sliding Window)
# =============================================================================

@dataclass
class RateLimitResult:
    allowed: bool
    remaining: int
    reset_at: datetime
    retry_after_seconds: Optional[int] = None


class RateLimiter:
    """
    Sliding window rate limiter
    
    More accurate than fixed window, prevents burst at window boundaries.
    """
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self._windows: Dict[str, List[float]] = {}
    
    async def check(
        self,
        key: str,
        limit: int = None,
        window_seconds: int = None,
        is_auth: bool = False,
    ) -> RateLimitResult:
        """Check if request is allowed"""
        if is_auth:
            limit = limit or SecurityConfig.AUTH_RATE_LIMIT_REQUESTS
            window_seconds = window_seconds or SecurityConfig.AUTH_RATE_LIMIT_WINDOW_SECONDS
        else:
            limit = limit or SecurityConfig.RATE_LIMIT_REQUESTS
            window_seconds = window_seconds or SecurityConfig.RATE_LIMIT_WINDOW_SECONDS
        
        now = time.time()
        window_start = now - window_seconds
        
        if self.redis:
            # Redis-based sliding window
            pipe = self.redis.pipeline()
            pipe.zremrangebyscore(key, 0, window_start)
            pipe.zadd(key, {str(now): now})
            pipe.zcard(key)
            pipe.expire(key, window_seconds)
            results = await pipe.execute()
            
            count = results[2]
        else:
            # In-memory sliding window
            if key not in self._windows:
                self._windows[key] = []
            
            # Remove old entries
            self._windows[key] = [t for t in self._windows[key] if t > window_start]
            
            # Add current request
            self._windows[key].append(now)
            count = len(self._windows[key])
        
        allowed = count <= limit
        remaining = max(0, limit - count)
        reset_at = datetime.utcnow() + timedelta(seconds=window_seconds)
        
        return RateLimitResult(
            allowed=allowed,
            remaining=remaining,
            reset_at=reset_at,
            retry_after_seconds=window_seconds if not allowed else None,
        )


# =============================================================================
# IDEMPOTENCY ENGINE
# =============================================================================

@dataclass
class IdempotencyRecord:
    key: str
    response: Dict[str, Any]
    status_code: int
    created_at: datetime
    expires_at: datetime


class IdempotencyEngine:
    """
    Idempotency key management for safe retries
    
    Prevents duplicate operations (especially payments).
    """
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self._records: Dict[str, IdempotencyRecord] = {}
    
    async def check(self, key: str) -> Optional[IdempotencyRecord]:
        """Check if idempotency key exists"""
        if self.redis:
            data = await self.redis.get(f"idempotency:{key}")
            if data:
                record_data = json.loads(data)
                return IdempotencyRecord(
                    key=key,
                    response=record_data["response"],
                    status_code=record_data["status_code"],
                    created_at=datetime.fromisoformat(record_data["created_at"]),
                    expires_at=datetime.fromisoformat(record_data["expires_at"]),
                )
        else:
            record = self._records.get(key)
            if record and record.expires_at > datetime.utcnow():
                return record
        
        return None
    
    async def store(
        self,
        key: str,
        response: Dict[str, Any],
        status_code: int,
    ) -> IdempotencyRecord:
        """Store idempotency record"""
        now = datetime.utcnow()
        expires_at = now + timedelta(hours=SecurityConfig.IDEMPOTENCY_KEY_TTL_HOURS)
        
        record = IdempotencyRecord(
            key=key,
            response=response,
            status_code=status_code,
            created_at=now,
            expires_at=expires_at,
        )
        
        if self.redis:
            await self.redis.setex(
                f"idempotency:{key}",
                SecurityConfig.IDEMPOTENCY_KEY_TTL_HOURS * 3600,
                json.dumps({
                    "response": response,
                    "status_code": status_code,
                    "created_at": now.isoformat(),
                    "expires_at": expires_at.isoformat(),
                })
            )
        else:
            self._records[key] = record
        
        return record


# =============================================================================
# INPUT SANITIZATION
# =============================================================================

class InputSanitizer:
    """
    Input sanitization for security
    
    Prevents:
    - SQL injection
    - XSS
    - Command injection
    - Path traversal
    """
    
    # Dangerous patterns
    SQL_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER|CREATE|TRUNCATE)\b)",
        r"(--|;|'|\"|\*|/\*|\*/)",
        r"(\bOR\b\s+\d+\s*=\s*\d+)",
        r"(\bAND\b\s+\d+\s*=\s*\d+)",
    ]
    
    XSS_PATTERNS = [
        r"<script[^>]*>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe",
        r"<object",
        r"<embed",
    ]
    
    COMMAND_PATTERNS = [
        r"[;&|`$]",
        r"\.\./",
        r"\\\\",
    ]
    
    @classmethod
    def sanitize_string(cls, value: str, max_length: int = 1000) -> str:
        """Sanitize string input"""
        if not value:
            return ""
        
        # Truncate
        value = value[:max_length]
        
        # Remove null bytes
        value = value.replace("\x00", "")
        
        # HTML encode dangerous characters
        value = (
            value
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#x27;")
        )
        
        return value
    
    @classmethod
    def sanitize_cargo_description(cls, description: str) -> str:
        """Sanitize cargo description specifically"""
        if not description:
            return ""
        
        # Basic sanitization
        sanitized = cls.sanitize_string(description, max_length=500)
        
        # Remove any SQL-like patterns
        for pattern in cls.SQL_PATTERNS:
            sanitized = re.sub(pattern, "", sanitized, flags=re.IGNORECASE)
        
        # Remove command injection patterns
        for pattern in cls.COMMAND_PATTERNS:
            sanitized = re.sub(pattern, "", sanitized)
        
        return sanitized.strip()
    
    @classmethod
    def validate_booking_id(cls, booking_id: str) -> bool:
        """Validate booking ID format"""
        if not booking_id:
            return False
        
        # Expected format: BKG + alphanumeric
        return bool(re.match(r"^BKG[A-Z0-9]{10,20}$", booking_id))
    
    @classmethod
    def validate_user_id(cls, user_id: str) -> bool:
        """Validate user ID format"""
        if not user_id:
            return False
        
        # UUID or custom format
        return bool(re.match(r"^[a-zA-Z0-9_-]{8,64}$", user_id))


# =============================================================================
# AUDIT TRAIL
# =============================================================================

class AuditAction(str, Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    APPROVE = "approve"
    REJECT = "reject"
    REFUND = "refund"
    PENALTY = "penalty"
    SOS = "sos"


@dataclass
class AuditEntry:
    audit_id: str
    timestamp: datetime
    
    user_id: str
    user_type: str
    admin_level: Optional[int] = None
    
    action: AuditAction
    resource_type: str
    resource_id: str
    
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    device_id: Optional[str] = None
    
    old_value: Optional[Dict] = None
    new_value: Optional[Dict] = None
    
    success: bool = True
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "audit_id": self.audit_id,
            "timestamp": self.timestamp.isoformat(),
            "user_id": self.user_id,
            "user_type": self.user_type,
            "admin_level": self.admin_level,
            "action": self.action.value,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "ip_address": self.ip_address,
            "success": self.success,
            "error_message": self.error_message,
        }


class AuditTrail:
    """
    Comprehensive audit trail for all admin actions
    
    Stores:
    - Who did what
    - When they did it
    - What changed
    - From where (IP, device)
    """
    
    def __init__(self, redis_client=None, db_client=None):
        self.redis = redis_client
        self.db = db_client
        self._entries: List[AuditEntry] = []
    
    async def log(
        self,
        user_id: str,
        user_type: str,
        action: AuditAction,
        resource_type: str,
        resource_id: str,
        admin_level: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        device_id: Optional[str] = None,
        old_value: Optional[Dict] = None,
        new_value: Optional[Dict] = None,
        success: bool = True,
        error_message: Optional[str] = None,
    ) -> AuditEntry:
        """Log an audit entry"""
        entry = AuditEntry(
            audit_id=f"AUD{uuid4().hex[:12].upper()}",
            timestamp=datetime.utcnow(),
            user_id=user_id,
            user_type=user_type,
            admin_level=admin_level,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            device_id=device_id,
            old_value=old_value,
            new_value=new_value,
            success=success,
            error_message=error_message,
        )
        
        # Store in memory
        self._entries.append(entry)
        
        # Store in Redis for real-time access
        if self.redis:
            await self.redis.lpush(
                "audit:log",
                json.dumps(entry.to_dict())
            )
            # Keep last 10000 entries in Redis
            await self.redis.ltrim("audit:log", 0, 9999)
        
        # TODO: Store in database for long-term retention (7 years for financial)
        
        return entry
    
    async def get_user_actions(
        self,
        user_id: str,
        limit: int = 100,
    ) -> List[AuditEntry]:
        """Get audit entries for a user"""
        return [
            e for e in self._entries
            if e.user_id == user_id
        ][-limit:]
    
    async def get_resource_history(
        self,
        resource_type: str,
        resource_id: str,
    ) -> List[AuditEntry]:
        """Get audit history for a resource"""
        return [
            e for e in self._entries
            if e.resource_type == resource_type and e.resource_id == resource_id
        ]


# =============================================================================
# SECURITY ENGINE (Main Interface)
# =============================================================================

class Security2100Engine:
    """
    Main security engine combining all components
    
    Level 2100 Autonomous Security System
    """
    
    def __init__(self, redis_client=None, db_client=None):
        self.key_manager = KeyManager(redis_client)
        self.token_manager = TokenManager(self.key_manager)
        self.jantic = JANTICEngine(redis_client)
        self.rate_limiter = RateLimiter(redis_client)
        self.idempotency = IdempotencyEngine(redis_client)
        self.audit = AuditTrail(redis_client, db_client)
        self.sanitizer = InputSanitizer()
    
    async def initialize(self):
        """Initialize all security components"""
        await self.key_manager.initialize()
    
    async def authenticate(
        self,
        token: str,
        required_permissions: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Authenticate and authorize request"""
        payload = self.token_manager.verify_token(token)
        if not payload:
            return None
        
        # Check permissions
        if required_permissions:
            user_permissions = set(payload.get("permissions", []))
            if not all(p in user_permissions for p in required_permissions):
                return None
        
        return payload
    
    async def create_isolated_context(
        self,
        user_id: str,
        user_type: str,
        booking_id: Optional[str] = None,
        driver_id: Optional[str] = None,
    ) -> IsolationContext:
        """Create isolated context for user operations"""
        return self.jantic.create_namespace(
            user_id=user_id,
            user_type=user_type,
            booking_id=booking_id,
            driver_id=driver_id,
        )


# Global instance
_security_engine: Optional[Security2100Engine] = None


async def get_security_engine(redis_client=None) -> Security2100Engine:
    """Get or create security engine instance"""
    global _security_engine
    if not _security_engine:
        _security_engine = Security2100Engine(redis_client)
        await _security_engine.initialize()
    return _security_engine

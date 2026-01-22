"""
Admin Authentication Endpoints
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta
from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import jwt

from app.core.config import settings


router = APIRouter()


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    status: str
    message: str
    data: Dict[str, Any]


def hash_password(password: str) -> str:
    """Simple password hashing for development."""
    return hashlib.sha256(password.encode()).hexdigest()


def create_jwt_token(user_data: Dict[str, Any]) -> str:
    """Create JWT token."""
    payload = {
        "user_id": user_data["id"],
        "username": user_data["username"],
        "admin_level": user_data["admin_level"],
        "exp": datetime.utcnow() + timedelta(days=7),
        "iat": datetime.utcnow(),
    }
    
    token = jwt.encode(payload, settings.NAVIGATE_JWT_SECRET, algorithm="HS256")
    return token


@router.post("/login/", response_model=LoginResponse)
async def admin_login(request: LoginRequest) -> LoginResponse:
    """
    Admin login endpoint.
    
    For development, accepts:
    - Username: admin
    - Password: admin123
    
    Returns JWT token for authenticated sessions.
    """
    # Development credentials
    # In production, query from database with proper password hashing
    if request.identifier == "admin" and request.password == "admin123":
        user_data = {
            "id": "admin_001",
            "username": "admin",
            "email": "admin@navigate.com",
            "admin_level": 4,
        }
        
        token = create_jwt_token(user_data)
        
        return LoginResponse(
            status="success",
            message="Login successful",
            data={
                "token": token,
                "user": user_data,
            }
        )
    
    raise HTTPException(
        status_code=401,
        detail="Invalid credentials"
    )


@router.post("/logout/")
async def admin_logout() -> Dict[str, str]:
    """Admin logout endpoint."""
    return {
        "status": "success",
        "message": "Logged out successfully"
    }


@router.get("/verify-token")
async def verify_token() -> Dict[str, Any]:
    """Verify JWT token validity."""
    # In production, verify token from Authorization header
    return {
        "status": "success",
        "valid": True,
    }

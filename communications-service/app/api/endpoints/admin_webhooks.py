from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, require_authenticated
from app.core.config import settings
from app.core.database import get_db
from app.models.webhooks import WebhookConfig

router = APIRouter(prefix="/admin/webhooks")


def _require_admin(ctx: AuthContext) -> str:
    role = str(ctx.claims.get("role") or "").strip().lower()
    if role not in ["admin", "admin_3", "admin_4", "admin-3", "admin-4"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return str(ctx.user_id)


class WebhookConfigCreateIn(BaseModel):
    service_name: str = Field(..., min_length=1, max_length=128)
    webhook_path: str = Field(..., min_length=1, max_length=256)
    is_active: bool = Field(default=True)
    auth_type: str = Field(default="none", pattern="^(none|header|hmac|basic)$")
    auth_config: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    notes: Optional[str] = None


class WebhookConfigUpdateIn(BaseModel):
    webhook_path: Optional[str] = Field(None, min_length=1, max_length=256)
    is_active: Optional[bool] = None
    auth_type: Optional[str] = Field(None, pattern="^(none|header|hmac|basic)$")
    auth_config: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None


class WebhookConfigOut(BaseModel):
    id: UUID
    service_name: str
    webhook_path: str
    full_webhook_url: str
    is_active: bool
    auth_type: str
    auth_config: Dict[str, Any]
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str]
    notes: Optional[str]


class WebhookConfigListOut(BaseModel):
    items: List[WebhookConfigOut]
    total: int


class SystemConfigOut(BaseModel):
    public_url: str
    environment: str
    has_msg91_key: bool
    available_services: List[str]


@router.get("/system-config", response_model=SystemConfigOut)
async def get_system_config(
    ctx: AuthContext = Depends(require_authenticated),
) -> SystemConfigOut:
    """Get system configuration for webhook setup."""
    _require_admin(ctx)
    
    public_url = settings.COMMS_PUBLIC_URL.strip() or "https://your-domain.com"
    
    return SystemConfigOut(
        public_url=public_url,
        environment=settings.ENV,
        has_msg91_key=bool(settings.MSG91_AUTHKEY.strip()),
        available_services=["msg91", "twilio", "firebase", "custom"]
    )


@router.post("/configs", response_model=WebhookConfigOut, status_code=status.HTTP_201_CREATED)
async def create_webhook_config(
    payload: WebhookConfigCreateIn,
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> WebhookConfigOut:
    """Create a new webhook configuration."""
    user_id = _require_admin(ctx)
    
    stmt = select(WebhookConfig).where(
        WebhookConfig.service_name == payload.service_name.strip().lower()
    )
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Webhook config for service '{payload.service_name}' already exists"
        )
    
    config = WebhookConfig(
        service_name=payload.service_name.strip().lower(),
        webhook_path=payload.webhook_path.strip(),
        is_active=payload.is_active,
        auth_type=payload.auth_type,
        auth_config=payload.auth_config,
        metadata=payload.metadata,
        created_by=user_id,
        notes=payload.notes,
    )
    
    db.add(config)
    await db.commit()
    await db.refresh(config)
    
    public_url = settings.COMMS_PUBLIC_URL.strip() or "https://your-domain.com"
    full_url = f"{public_url.rstrip('/')}{config.webhook_path}"
    
    return WebhookConfigOut(
        id=config.id,
        service_name=config.service_name,
        webhook_path=config.webhook_path,
        full_webhook_url=full_url,
        is_active=config.is_active,
        auth_type=config.auth_type,
        auth_config=config.auth_config,
        metadata=config.metadata,
        created_at=config.created_at,
        updated_at=config.updated_at,
        created_by=config.created_by,
        notes=config.notes,
    )


@router.get("/configs", response_model=WebhookConfigListOut)
async def list_webhook_configs(
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> WebhookConfigListOut:
    """List all webhook configurations."""
    _require_admin(ctx)
    
    stmt = select(WebhookConfig).order_by(WebhookConfig.created_at.desc())
    result = await db.execute(stmt)
    configs = result.scalars().all()
    
    public_url = settings.COMMS_PUBLIC_URL.strip() or "https://your-domain.com"
    
    items = [
        WebhookConfigOut(
            id=config.id,
            service_name=config.service_name,
            webhook_path=config.webhook_path,
            full_webhook_url=f"{public_url.rstrip('/')}{config.webhook_path}",
            is_active=config.is_active,
            auth_type=config.auth_type,
            auth_config=config.auth_config,
            metadata=config.metadata,
            created_at=config.created_at,
            updated_at=config.updated_at,
            created_by=config.created_by,
            notes=config.notes,
        )
        for config in configs
    ]
    
    return WebhookConfigListOut(items=items, total=len(items))


@router.get("/configs/{service_name}", response_model=WebhookConfigOut)
async def get_webhook_config(
    service_name: str,
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> WebhookConfigOut:
    """Get webhook configuration for a specific service."""
    _require_admin(ctx)
    
    stmt = select(WebhookConfig).where(
        WebhookConfig.service_name == service_name.strip().lower()
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Webhook config for service '{service_name}' not found"
        )
    
    public_url = settings.COMMS_PUBLIC_URL.strip() or "https://your-domain.com"
    full_url = f"{public_url.rstrip('/')}{config.webhook_path}"
    
    return WebhookConfigOut(
        id=config.id,
        service_name=config.service_name,
        webhook_path=config.webhook_path,
        full_webhook_url=full_url,
        is_active=config.is_active,
        auth_type=config.auth_type,
        auth_config=config.auth_config,
        metadata=config.metadata,
        created_at=config.created_at,
        updated_at=config.updated_at,
        created_by=config.created_by,
        notes=config.notes,
    )


@router.patch("/configs/{service_name}", response_model=WebhookConfigOut)
async def update_webhook_config(
    service_name: str,
    payload: WebhookConfigUpdateIn,
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> WebhookConfigOut:
    """Update webhook configuration."""
    _require_admin(ctx)
    
    stmt = select(WebhookConfig).where(
        WebhookConfig.service_name == service_name.strip().lower()
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Webhook config for service '{service_name}' not found"
        )
    
    if payload.webhook_path is not None:
        config.webhook_path = payload.webhook_path.strip()
    if payload.is_active is not None:
        config.is_active = payload.is_active
    if payload.auth_type is not None:
        config.auth_type = payload.auth_type
    if payload.auth_config is not None:
        config.auth_config = payload.auth_config
    if payload.metadata is not None:
        config.metadata = payload.metadata
    if payload.notes is not None:
        config.notes = payload.notes
    
    config.updated_at = datetime.now(timezone.utc)
    
    await db.commit()
    await db.refresh(config)
    
    public_url = settings.COMMS_PUBLIC_URL.strip() or "https://your-domain.com"
    full_url = f"{public_url.rstrip('/')}{config.webhook_path}"
    
    return WebhookConfigOut(
        id=config.id,
        service_name=config.service_name,
        webhook_path=config.webhook_path,
        full_webhook_url=full_url,
        is_active=config.is_active,
        auth_type=config.auth_type,
        auth_config=config.auth_config,
        metadata=config.metadata,
        created_at=config.created_at,
        updated_at=config.updated_at,
        created_by=config.created_by,
        notes=config.notes,
    )


@router.delete("/configs/{service_name}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook_config(
    service_name: str,
    ctx: AuthContext = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete webhook configuration."""
    _require_admin(ctx)
    
    stmt = select(WebhookConfig).where(
        WebhookConfig.service_name == service_name.strip().lower()
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Webhook config for service '{service_name}' not found"
        )
    
    await db.delete(config)
    await db.commit()

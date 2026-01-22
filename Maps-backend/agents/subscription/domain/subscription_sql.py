from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel

from domain.subscription_entities import SubscriptionStatus, SubscriptionTier, _calculate_month_end


class Subscription(SQLModel, table=True):
    __tablename__ = "subscriptions"

    subscription_id: str = Field(primary_key=True, index=True)
    passenger_id: str = Field(index=True)

    tier: SubscriptionTier
    status: SubscriptionStatus = Field(default=SubscriptionStatus.ACTIVE)

    start_date: datetime = Field(default_factory=datetime.utcnow)
    expiry_date: datetime = Field(default_factory=_calculate_month_end)

    auto_renew: bool = Field(default=True)
    cancel_at_period_end: bool = Field(default=False)
    cancelled_at: Optional[datetime] = Field(default=None)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    metadata_: Dict[str, Any] = Field(default_factory=dict, sa_column=Column("metadata", JSON))

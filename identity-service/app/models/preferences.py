from typing import Optional

from sqlalchemy import Boolean, Float, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class DriverPreferences(Base):
    __tablename__ = "driver_preferences"

    user_id: Mapped[str] = mapped_column(String(length=128), primary_key=True)
    auto_bid_enabled: Mapped[bool] = mapped_column(
        Boolean(),
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    min_profit_margin: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)


class RiderPreferences(Base):
    __tablename__ = "rider_preferences"

    user_id: Mapped[str] = mapped_column(String(length=128), primary_key=True)
    auto_bid_enabled: Mapped[bool] = mapped_column(
        Boolean(),
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    min_profit_margin: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)

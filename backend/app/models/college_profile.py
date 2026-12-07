"""Профиль образовательной организации (колледжа)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CollegeProfile(Base):
    """Единственная запись с реквизитами образовательной организации."""

    __tablename__ = "college_profile"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    ministry_name: Mapped[str] = mapped_column(
        String(255), nullable=False, default="Министерство образования Кузбасса"
    )
    organization_name: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    organization_short_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

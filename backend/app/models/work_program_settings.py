"""Глобальные настройки рабочих программ."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.db.base import Base

JsonType = JSON().with_variant(JSONB, "postgresql")


class WorkProgramSettings(Base):
    """Singleton-настройки: какие виды работы входят в практическую подготовку."""

    __tablename__ = "work_program_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    practical_components: Mapped[list[str]] = mapped_column(JsonType, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

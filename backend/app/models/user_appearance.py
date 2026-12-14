"""Личные настройки внешнего вида конкретного пользователя: палитра и режим темы."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Режим темы: «system» — следовать системной теме браузера/ОС.
ThemeMode = str  # "system" | "light" | "dark" (валидация в Pydantic-схемах)


class UserAppearance(Base):
    """Настройки внешнего вида пользователя: тема None = тема сайта по умолчанию."""

    __tablename__ = "user_appearance"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    # None — используется тема сайта по умолчанию (site_appearance.theme).
    theme: Mapped[str | None] = mapped_column(String(32), nullable=True)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

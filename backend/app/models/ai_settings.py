"""Настройки OpenAI-совместимого ИИ (администрируются в интерфейсе)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AiSettings(Base):
    """Singleton-настройки провайдера ИИ: ссылка, ключ и модель.

    Ключ хранится в базе и никогда не возвращается наружу целиком —
    только признак «задан» и короткая подсказка.
    """

    __tablename__ = "ai_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    # Базовый URL OpenAI-совместимого API, например https://api.openai.com/v1
    base_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    api_key: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    model: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    # Умеет ли модель принимать response_format json_object. Проверяется
    # один раз — при смене провайдера/модели; None — проверка не проводилась.
    supports_response_format: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

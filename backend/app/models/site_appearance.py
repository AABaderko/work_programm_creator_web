"""Настройки внешнего вида сайта: цветовая палитра и логотип."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SiteAppearance(Base):
    """Единственная запись настроек внешнего вида: тема палитры и логотип."""

    __tablename__ = "site_appearance"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    theme: Mapped[str] = mapped_column(String(32), nullable=False, default="default")
    site_name: Mapped[str] = mapped_column(
        String(100), nullable=False, default="Work Program Creator"
    )
    # Подложка (рамка/фон) под логотипом в шапке сайта.
    logo_backdrop: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    logo_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("stored_files.id"),
        nullable=True,
    )
    favicon_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("stored_files.id"),
        nullable=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

"""Справочник источников для списка литературы (ГОСТ Р 7.0.100-2018)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.bibliography import PUBLICATION_LANGUAGE_RU
from app.db.base import Base, UserFkType


class Publication(Base):
    """Источник справочника печатных и электронных изданий.

    Поля соответствуют областям описания по ГОСТ Р 7.0.100-2018;
    готовая строка ссылки собирается из них автоматически.
    """

    __tablename__ = "publications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    language: Mapped[str] = mapped_column(
        String(10), nullable=False, default=PUBLICATION_LANGUAGE_RU
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    authors: Mapped[str] = mapped_column(Text, nullable=False, default="")
    title_info: Mapped[str] = mapped_column(Text, nullable=False, default="")
    responsibility: Mapped[str] = mapped_column(Text, nullable=False, default="")
    edition_info: Mapped[str] = mapped_column(Text, nullable=False, default="")
    place: Mapped[str] = mapped_column(Text, nullable=False, default="")
    publisher: Mapped[str] = mapped_column(Text, nullable=False, default="")
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pages: Mapped[str] = mapped_column(Text, nullable=False, default="")
    physical_info: Mapped[str] = mapped_column(Text, nullable=False, default="")
    series: Mapped[str] = mapped_column(Text, nullable=False, default="")
    series_issn: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    isbn: Mapped[str] = mapped_column(Text, nullable=False, default="")
    container_title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    issue: Mapped[str] = mapped_column(Text, nullable=False, default="")
    url: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UserFkType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

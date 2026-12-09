"""Извлечённые ИИ программы внутри одного файла примерных программ."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.db.base import Base

JsonType = JSON().with_variant(JSONB, "postgresql")


class SampleProgramContent(Base):
    """Одна программа, найденная ИИ в загруженном файле.

    В одном файле может быть несколько рабочих программ, поэтому файл
    разбирается на отдельные записи с общей ссылкой на файл. Структура
    программы (разделы, темы, умения, знания, оценочные средства и издания)
    хранится в поле `data` в формате, соответствующем рабочим программам.
    """

    __tablename__ = "sample_program_contents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    sample_program_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("sample_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    discipline_code: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    discipline_name: Mapped[str] = mapped_column(String(500), nullable=False)
    spec_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    data: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

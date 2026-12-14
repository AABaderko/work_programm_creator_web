"""Предопределённые шаблоны документов (рабочие программы, КТП).

Записи шаблонов создаёт только backend при старте приложения: пользователи
не могут добавлять новые виды и типы шаблонов, лишь скачивать и загружать
файлы к уже заведённым шаблонам.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.stored_file import StoredFile


class TemplateGroup(StrEnum):
    """Группа шаблонов. Новые группы добавляются только в backend."""

    WORK_PROGRAMS = "work_programs"
    CALENDAR_PLANS = "calendar_plans"


class DocumentTemplate(Base):
    """Шаблон документа, известный системе заранее (системный справочник)."""

    __tablename__ = "document_templates"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    group: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    file: Mapped[StoredFile | None] = relationship()

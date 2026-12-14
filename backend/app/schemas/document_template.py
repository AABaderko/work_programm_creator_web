"""Схемы предопределённых шаблонов документов."""

from __future__ import annotations

from datetime import datetime

from pydantic import UUID4, BaseModel, ConfigDict


class TemplateFileRead(BaseModel):
    """Файл, приложенный к шаблону."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID4
    original_name: str
    size: int
    uploaded_at: datetime


class TemplateRead(BaseModel):
    """Шаблон документа из системного справочника."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID4
    code: str
    group: str
    name: str
    description: str | None
    file: TemplateFileRead | None
    updated_at: datetime


class TemplateList(BaseModel):
    """Список шаблонов."""

    items: list[TemplateRead]
    total: int

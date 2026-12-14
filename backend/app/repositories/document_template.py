"""Доступ к таблице предопределённых шаблонов документов."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document_template import DocumentTemplate


class DocumentTemplateRepository:
    """Читает системный справочник шаблонов."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, template_id: uuid.UUID) -> DocumentTemplate | None:
        result = await self._session.execute(
            select(DocumentTemplate)
            .where(DocumentTemplate.id == template_id)
            .options(selectinload(DocumentTemplate.file))
        )
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> DocumentTemplate | None:
        result = await self._session.execute(
            select(DocumentTemplate)
            .where(DocumentTemplate.code == code)
            .options(selectinload(DocumentTemplate.file))
        )
        return result.scalar_one_or_none()

    async def get_by_id_fresh(self, template_id: uuid.UUID) -> DocumentTemplate | None:
        """Перечитать запись заново, включая связи (после изменений и commit)."""
        result = await self._session.execute(
            select(DocumentTemplate)
            .where(DocumentTemplate.id == template_id)
            .options(selectinload(DocumentTemplate.file))
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def list_all(self) -> list[DocumentTemplate]:
        result = await self._session.execute(
            select(DocumentTemplate)
            .options(selectinload(DocumentTemplate.file))
            .order_by(DocumentTemplate.group, DocumentTemplate.name)
        )
        return list(result.scalars().all())


"""Системный справочник шаблонов документов.

Записи создаёт только backend (см. `core/document_templates.py`), пользователи
могут лишь скачивать файлы шаблонов и загружать свои изменённые версии.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.document_templates import SYSTEM_TEMPLATES
from app.core.docx_renderer import DocxTemplateRenderer
from app.core.exceptions import NotFoundError, ValidationError
from app.models.document_template import DocumentTemplate
from app.models.stored_file import StoredFile
from app.repositories.document_template import DocumentTemplateRepository
from app.services.stored_file import StoredFileService
from app.storage import FileStorage, get_file_storage

if TYPE_CHECKING:
    from pathlib import Path

DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
DOCX_SUFFIX = ".docx"


class DocumentTemplateService:
    """Просмотр, скачивание и загрузка файлов системных шаблонов."""

    def __init__(self, session: AsyncSession, files: StoredFileService) -> None:
        self._session = session
        self._files = files
        self._templates = DocumentTemplateRepository(session)

    async def list_templates(self) -> list[DocumentTemplate]:
        return await self._templates.list_all()

    async def get_file(self, template_id: uuid.UUID) -> tuple[StoredFile, bytes]:
        template = await self._get_template(template_id)
        if template.file_id is None:
            raise NotFoundError("Файл шаблона не найден")
        return await self._files.read(template.file_id)

    async def upload_file(
        self,
        template_id: uuid.UUID,
        content: bytes,
        file_name: str,
        content_type: str | None,
    ) -> DocumentTemplate:
        """Заменить файл шаблона загруженной версией. Новые записи не создаёт."""
        template = await self._get_template(template_id)
        _validate_upload(content, file_name)
        previous_file_id = template.file_id
        stored_file = await self._files.save(content, file_name, content_type)
        template.file_id = stored_file.id
        template.file = stored_file
        await self._session.commit()
        if previous_file_id is not None:
            await self._files.delete(previous_file_id)
        reloaded = await self._templates.get_by_id_fresh(template_id)
        if reloaded is None:  # pragma: no cover — запись только что была в БД
            raise NotFoundError("Шаблон не найден")
        return reloaded

    async def build_renderer(self, code: str) -> DocxTemplateRenderer | None:
        """Рендерер из шаблона справочника; None — если файла нет в БД."""
        template = await self._templates.get_by_code(code)
        if template is None or template.file_id is None:
            return None
        _, content = await self._files.read(template.file_id)
        return DocxTemplateRenderer(content)

    async def _get_template(self, template_id: uuid.UUID) -> DocumentTemplate:
        template = await self._templates.get_by_id(template_id)
        if template is None:
            raise NotFoundError("Шаблон не найден")
        return template


def _validate_upload(content: bytes, file_name: str) -> None:
    if not content:
        raise ValidationError("Файл шаблона пуст")
    if Path(file_name).suffix.lower() != DOCX_SUFFIX:
        raise ValidationError("Шаблон должен быть файлом в формате DOCX")


async def seed_system_templates(
    session: AsyncSession,
    settings: Settings,
    storage: FileStorage | None = None,
) -> None:
    """Идемпотентно создать системные шаблоны и их файлы по умолчанию."""
    files = StoredFileService(session, storage if storage is not None else get_file_storage())
    templates = DocumentTemplateRepository(session)
    for definition in SYSTEM_TEMPLATES:
        template = await templates.get_by_code(definition.code)
        if template is None:
            template = DocumentTemplate(
                code=definition.code,
                group=definition.group.value,
                name=definition.name,
                description=definition.description,
            )
            session.add(template)
            await session.flush()
        else:
            template.group = definition.group.value
            template.name = definition.name
            template.description = definition.description
        if definition.default_file and template.file_id is None:
            default_path = _default_file_path(settings, definition.code)
            if default_path is not None:
                stored_file = await files.save(
                    default_path.read_bytes(),
                    default_path.name,
                    DOCX_CONTENT_TYPE,
                )
                template.file_id = stored_file.id
    await session.commit()


def _default_file_path(settings: Settings, code: str) -> Path | None:
    """Путь к файлу по умолчанию для шаблона, который его поддерживает."""
    from app.core.document_templates import KTP_BASE_CODE, WORK_PROGRAM_BASE_CODE

    if code == WORK_PROGRAM_BASE_CODE:
        path = settings.work_program_template_path
    elif code == KTP_BASE_CODE:
        path = settings.ktp_template_path
    else:
        return None
    return path if path.is_file() else None

"""Сохранение и выдача файлов через хранилище."""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.stored_file import StoredFile
from app.repositories.stored_file import StoredFileRepository
from app.storage.base import FileStorage


class StoredFileService:
    """Общая логика для всех ресурсов, работающих с загруженными файлами."""

    def __init__(self, session: AsyncSession, storage: FileStorage) -> None:
        self._session = session
        self._storage = storage
        self._files = StoredFileRepository(session)

    async def save(
        self, content: bytes, file_name: str, content_type: str | None = None
    ) -> StoredFile:
        original_name = Path(file_name).name[:255] or "file"
        suffix = Path(original_name).suffix
        if len(suffix) > 16 or not suffix.replace(".", "").isalnum():
            suffix = ""
        stored_file = StoredFile(
            original_name=original_name,
            content_type=content_type[:100] if content_type else None,
            size=len(content),
            storage_key=await self._storage.save(content, suffix),
        )
        await self._files.add(stored_file)
        return stored_file

    async def discard(self, stored_file: StoredFile) -> None:
        """Удалить физический файл, если транзакция владельца откатилась."""
        await self._storage.delete(stored_file.storage_key)

    async def read(self, file_id: uuid.UUID) -> tuple[StoredFile, bytes]:
        stored_file = await self._files.get_by_id(file_id)
        if stored_file is None:
            raise NotFoundError("Файл не найден")
        try:
            content = await self._storage.read(stored_file.storage_key)
        except FileNotFoundError as error:
            raise NotFoundError("Файл не найден") from error
        return stored_file, content

    async def delete(self, file_id: uuid.UUID | None) -> None:
        """Удалить файл после завершения основной транзакции владельца."""
        if file_id is None:
            return
        stored_file = await self._files.get_by_id(file_id)
        if stored_file is None:
            return
        await self._storage.delete(stored_file.storage_key)
        await self._files.delete(stored_file)
        await self._session.commit()

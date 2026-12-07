"""Доступ к метаданным загруженных файлов."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.stored_file import StoredFile


class StoredFileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, file_id: uuid.UUID) -> StoredFile | None:
        result = await self._session.execute(select(StoredFile).where(StoredFile.id == file_id))
        return result.scalar_one_or_none()

    async def add(self, stored_file: StoredFile) -> None:
        self._session.add(stored_file)
        await self._session.flush()

    async def delete(self, stored_file: StoredFile) -> None:
        await self._session.delete(stored_file)
        await self._session.flush()

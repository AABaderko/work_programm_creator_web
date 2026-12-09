"""Доступ к справочнику источников и учёт их использования в программах."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.publication import Publication
from app.models.work_program import WorkProgramEdition


class PublicationRepository:
    """CRUD-запросы к справочнику печатных и электронных изданий."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, publication_id: uuid.UUID) -> Publication | None:
        result = await self._session.execute(
            select(Publication).where(Publication.id == publication_id)
        )
        return result.scalar_one_or_none()

    async def list_by_ids(self, publication_ids: list[uuid.UUID]) -> list[Publication]:
        result = await self._session.execute(
            select(Publication).where(Publication.id.in_(publication_ids))
        )
        return list(result.scalars().all())

    async def list_all(self, search: str | None = None) -> list[Publication]:
        statement = select(Publication)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(
                Publication.title.ilike(pattern)
                | Publication.authors.ilike(pattern)
                | Publication.container_title.ilike(pattern)
            )
        return list((await self._session.execute(statement)).scalars().all())

    async def count_usage(self, publication_id: uuid.UUID) -> int:
        """Сколько рабочих программ ссылаются на источник."""
        result = await self._session.execute(
            select(func.count())
            .select_from(WorkProgramEdition)
            .where(WorkProgramEdition.publication_id == publication_id)
        )
        return int(result.scalar_one())

    async def find_similar(
        self, *, title: str, authors: str, year: int | None
    ) -> Publication | None:
        """Найти дубликат источника по ключевым параметрам.

        Ключевые параметры: название и авторы (без регистра, сравнение в
        Python, чтобы не зависеть от локали БД) и год, если он известен в
        новой записи. Остальные поля (URL, издательство, страницы и т.д.) у
        источников из разных файлов могут разниться и в сверке не участвуют.
        """
        key_title = " ".join(title.split()).lower()
        key_authors = " ".join(authors.split()).lower()
        statement = select(Publication)
        if year is not None:
            statement = statement.where(Publication.year == year)
        candidates = (await self._session.execute(statement)).scalars().all()
        for publication in candidates:
            if " ".join(publication.title.split()).lower() != key_title:
                continue
            if key_authors and " ".join(publication.authors.split()).lower() != key_authors:
                continue
            return publication
        return None

    async def add(self, publication: Publication) -> None:
        self._session.add(publication)
        await self._session.flush()

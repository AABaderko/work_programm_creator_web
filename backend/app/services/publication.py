"""Бизнес-логика справочника печатных и электронных изданий."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.bibliography import sort_publications
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.publication import Publication
from app.models.user import User
from app.repositories.publication import PublicationRepository
from app.schemas.publication import PublicationCreate, PublicationRead, PublicationUpdate

_PRIVILEGED_ROLE_CODES = frozenset({"admin", "manager"})


class PublicationService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._publications = PublicationRepository(session)

    # ------------------------------------------------------------------ чтение
    async def list_read(
        self, *, search: str | None, skip: int, limit: int
    ) -> tuple[list[PublicationRead], int]:
        items = await self._publications.list_all(search)
        ordered = sort_publications(items)
        total = len(ordered)
        window = ordered[skip : skip + limit]
        return [self.to_read(item) for item in window], total

    async def get_publication(self, publication_id: uuid.UUID) -> Publication:
        publication = await self._publications.get_by_id(publication_id)
        if publication is None:
            raise NotFoundError("Источник не найден в справочнике изданий")
        return publication

    # ------------------------------------------------------------------ запись
    async def create_publication(self, payload: PublicationCreate, user: User) -> PublicationRead:
        publication = Publication(**payload.model_dump(), created_by_id=user.id)
        self._session.add(publication)
        await self._session.commit()
        await self._session.refresh(publication)
        return self.to_read(publication)

    async def update_publication(
        self, publication_id: uuid.UUID, payload: PublicationUpdate, user: User
    ) -> PublicationRead:
        publication = await self.get_publication(publication_id)
        self._ensure_can_edit(publication, user)
        merged = {field: getattr(publication, field) for field in PublicationCreate.model_fields}
        merged.update(payload.model_dump(exclude_unset=True))
        validated = PublicationCreate.model_validate(merged)
        for field, value in validated.model_dump().items():
            setattr(publication, field, value)
        await self._session.commit()
        await self._session.refresh(publication)
        return self.to_read(publication)

    async def delete_publication(self, publication_id: uuid.UUID, user: User) -> None:
        publication = await self.get_publication(publication_id)
        self._ensure_can_edit(publication, user)
        if await self._publications.count_usage(publication.id) > 0:
            raise ConflictError("Источник используется в рабочих программах и не может быть удалён")
        await self._session.delete(publication)
        await self._session.commit()

    # ------------------------------------------------------------------ ответы
    def to_read(self, publication: Publication) -> PublicationRead:
        return PublicationRead.model_validate(publication)

    def _ensure_can_edit(self, publication: Publication, user: User) -> None:
        """Свои записи правит автор, чужие — только администратор или менеджер."""
        privileged = user.is_superuser or user.role.code in _PRIVILEGED_ROLE_CODES
        if publication.created_by_id == user.id or privileged:
            return
        raise ForbiddenError("Изменять можно только свои записи справочника изданий")

"""Общая бизнес-логика для таблиц учебного плана."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.db.base import Base
from app.repositories.educational_plan import EducationalPlanRepository
from app.repositories.plan_base import PlanEntityRepository


def _normalize(value: object) -> object:
    """Pydantic date -> datetime для колонок DateTime."""
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    if isinstance(value, date):
        return datetime.combine(value, time.min, tzinfo=UTC)
    return value


class PlanEntityService[ModelT: Base]:
    """Базовые CRUD-операции без HTTP-зависимостей."""

    def __init__(
        self,
        session: AsyncSession,
        model: type[ModelT],
        repository: PlanEntityRepository[ModelT],
        entity_label: str,
    ) -> None:
        self._session = session
        self._model = model
        self._repository = repository
        self._entity_label = entity_label
        self._plans = EducationalPlanRepository(session)

    async def list_entities(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> tuple[list[ModelT], int]:
        items = await self._repository.list_by_owner(owner_id, skip=skip, limit=limit)
        total = await self._repository.count_by_owner(owner_id)
        return items, total

    async def get_entity(self, entity_id: uuid.UUID) -> ModelT:
        entity = await self._repository.get_by_id(entity_id)
        if entity is None:
            raise NotFoundError(f"{self._entity_label} не найден")
        return entity

    async def _touch_plan(self, entity: ModelT) -> None:
        """Отметить ручное изменение записи в дате изменения плана."""
        plan_id = await self._repository.resolve_plan_id(entity)
        if plan_id is not None:
            await self._plans.touch(plan_id, datetime.now(UTC))

    async def create_entity(self, payload: BaseModel) -> ModelT:
        data = {
            key: _normalize(value) for key, value in payload.model_dump(exclude_unset=True).items()
        }
        entity = self._model(**data)
        await self._touch_plan(entity)
        await self._repository.add(entity)
        return entity

    async def update_entity(self, entity_id: uuid.UUID, payload: BaseModel) -> ModelT:
        entity = await self.get_entity(entity_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(entity, key, _normalize(value))
        await self._touch_plan(entity)
        await self._repository.add(entity)
        return entity

    async def delete_entity(self, entity_id: uuid.UUID) -> None:
        entity = await self.get_entity(entity_id)
        await self._touch_plan(entity)
        await self._repository.delete(entity)

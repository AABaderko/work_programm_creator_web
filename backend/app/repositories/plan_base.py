"""Общий доступ к БД для таблиц учебного плана."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from typing import Any, cast

from sqlalchemy import func, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.elements import ColumnElement

from app.db.base import Base

type PlanIdResolver[ModelT: Base] = Callable[[ModelT], Awaitable[uuid.UUID | None]]


class ParentPlanIdResolver[ModelT: Base]:
    """Находит plan_id дочерней записи через родительскую таблицу."""

    def __init__(
        self,
        session: AsyncSession,
        parent_id_column: InstrumentedAttribute[uuid.UUID],
        plan_id_column: InstrumentedAttribute[uuid.UUID],
        foreign_key: str,
    ) -> None:
        self._session = session
        self._parent_id_column = parent_id_column
        self._plan_id_column = plan_id_column
        self._foreign_key = foreign_key

    async def __call__(self, entity: ModelT) -> uuid.UUID | None:
        parent_id = getattr(entity, self._foreign_key)
        if parent_id is None:
            return None
        result = await self._session.execute(
            select(self._plan_id_column).where(self._parent_id_column == parent_id)
        )
        value = result.scalar_one_or_none()
        return value if isinstance(value, uuid.UUID) else None


class PlanEntityRepository[ModelT: Base]:
    """CRUD-запросы к таблице, принадлежащей другому справочнику."""

    def __init__(
        self,
        session: AsyncSession,
        model: type[ModelT],
        owner_filter: Callable[[uuid.UUID], ColumnElement[bool]],
        order_column: ColumnElement[Any] | InstrumentedAttribute[Any],
        position_column: ColumnElement[Any] | InstrumentedAttribute[Any] | None = None,
        plan_id_resolver: PlanIdResolver[ModelT] | None = None,
    ) -> None:
        self._session = session
        self._model = model
        self._owner_filter = owner_filter
        self._order_column = order_column
        self._position_column = position_column
        self._plan_id_resolver = plan_id_resolver

    async def get_by_id(self, entity_id: uuid.UUID) -> ModelT | None:
        id_column = cast(ColumnElement[bool], inspect(self._model).primary_key[0])
        result = await self._session.execute(select(self._model).where(id_column == entity_id))
        return result.scalar_one_or_none()

    async def resolve_plan_id(self, entity: ModelT) -> uuid.UUID | None:
        """Определить план, к которому относится запись."""
        if self._plan_id_resolver is not None:
            return await self._plan_id_resolver(entity)
        plan_id = getattr(entity, "plan_id", None)
        return plan_id if isinstance(plan_id, uuid.UUID) else None

    async def list_by_owner(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[ModelT]:
        result = await self._session.execute(
            select(self._model)
            .where(self._owner_filter(owner_id))
            .order_by(self._order_column)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_owner(self, owner_id: uuid.UUID) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(self._model).where(self._owner_filter(owner_id))
        )
        return int(result.scalar_one())

    async def next_position(self, owner_id: uuid.UUID) -> int:
        """Следующий порядковый номер в пределах владельца (0, если нет колонки)."""
        if self._position_column is None:
            return 0
        result = await self._session.execute(
            select(func.max(self._position_column)).where(self._owner_filter(owner_id))
        )
        latest = result.scalar_one()
        return 0 if latest is None else int(latest) + 1

    async def add(self, entity: ModelT) -> None:
        self._session.add(entity)
        await self._session.commit()
        await self._session.refresh(entity)

    async def delete(self, entity: ModelT) -> None:
        await self._session.delete(entity)
        await self._session.commit()

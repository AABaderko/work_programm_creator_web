"""Общий доступ к БД для таблиц учебного плана."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any, cast

from sqlalchemy import func, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.elements import ColumnElement

from app.db.base import Base


class PlanEntityRepository[ModelT: Base]:
    """CRUD-запросы к таблице, принадлежащей другому справочнику."""

    def __init__(
        self,
        session: AsyncSession,
        model: type[ModelT],
        owner_filter: Callable[[uuid.UUID], ColumnElement[bool]],
        order_column: ColumnElement[Any] | InstrumentedAttribute[Any],
        position_column: ColumnElement[Any] | InstrumentedAttribute[Any] | None = None,
    ) -> None:
        self._session = session
        self._model = model
        self._owner_filter = owner_filter
        self._order_column = order_column
        self._position_column = position_column

    async def get_by_id(self, entity_id: uuid.UUID) -> ModelT | None:
        id_column = cast(ColumnElement[bool], inspect(self._model).primary_key[0])
        result = await self._session.execute(select(self._model).where(id_column == entity_id))
        return result.scalar_one_or_none()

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

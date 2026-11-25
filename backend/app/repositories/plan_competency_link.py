"""Связи с компетенциями, отсортированные по уникальному номеру компетенции."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.elements import ColumnElement

from app.db.base import Base
from app.models.competency import Competency
from app.repositories.plan_base import PlanEntityRepository


class CompetencyLinkRepository[ModelT: Base](PlanEntityRepository[ModelT]):
    """CRUD связи, где строки упорядочиваются по Competency.code."""

    def __init__(
        self,
        session: AsyncSession,
        model: type[ModelT],
        owner_filter: Callable[[uuid.UUID], ColumnElement[bool]],
        competency_id_column: InstrumentedAttribute[Any],
    ) -> None:
        super().__init__(session, model, owner_filter, Competency.code)
        self._competency_id_column = competency_id_column

    async def list_by_owner(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[ModelT]:
        result = await self._session.execute(
            select(self._model)
            .join(Competency, self._competency_id_column == Competency.id)
            .where(self._owner_filter(owner_id))
            .order_by(Competency.code)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

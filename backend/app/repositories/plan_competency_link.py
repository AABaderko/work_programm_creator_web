"""Связи с компетенциями, отсортированные по индексу компетенции."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.elements import ColumnElement

from app.core.competency_order import competency_index_key
from app.db.base import Base
from app.models.competency import Competency
from app.repositories.plan_base import PlanEntityRepository, PlanIdResolver


class CompetencyLinkRepository[ModelT: Base](PlanEntityRepository[ModelT]):
    """CRUD связи, где строки упорядочиваются по индексу компетенции."""

    def __init__(
        self,
        session: AsyncSession,
        model: type[ModelT],
        owner_filter: Callable[[uuid.UUID], ColumnElement[bool]],
        competency_id_column: InstrumentedAttribute[Any],
        plan_id_resolver: PlanIdResolver[ModelT] | None = None,
    ) -> None:
        super().__init__(
            session,
            model,
            owner_filter,
            Competency.code,
            plan_id_resolver=plan_id_resolver,
        )
        self._competency_id_column = competency_id_column

    async def list_by_owner(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[ModelT]:
        result = await self._session.execute(
            select(self._model, Competency)
            .join(Competency, self._competency_id_column == Competency.id)
            .where(self._owner_filter(owner_id))
        )
        rows = [(link, competency) for link, competency in result.all()]
        rows.sort(key=lambda row: (competency_index_key(row[1].index), row[1].code, row[1].id))
        return [link for link, _competency in rows[skip : skip + limit]]

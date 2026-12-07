"""Доступ к компетенциям учебного плана."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.competency_order import competency_index_key
from app.models.competency import Competency
from app.models.discipline import DisciplineCompetency
from app.repositories.plan_base import PlanEntityRepository


class CompetencyRepository(PlanEntityRepository[Competency]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            session,
            Competency,
            lambda plan_id: Competency.plan_id == plan_id,
            Competency.code,
        )

    async def list_by_owner(
        self, plan_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[Competency]:
        result = await self._session.execute(
            select(Competency).where(Competency.plan_id == plan_id)
        )
        items = list(result.scalars().all())
        items.sort(key=lambda item: (competency_index_key(item.index), item.code, item.id))
        return items[skip : skip + limit]

    async def get_by_code(self, plan_id: uuid.UUID, code: int) -> Competency | None:
        result = await self._session.execute(
            select(Competency).where(
                Competency.plan_id == plan_id,
                Competency.code == code,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_discipline(self, discipline_id: uuid.UUID) -> list[Competency]:
        """Компетенции, привязанные к дисциплине, в естественном порядке индексов."""
        result = await self._session.execute(
            select(Competency)
            .join(DisciplineCompetency, DisciplineCompetency.competency_id == Competency.id)
            .where(DisciplineCompetency.discipline_id == discipline_id)
        )
        items = list(result.scalars().all())
        items.sort(key=lambda item: (competency_index_key(item.index), item.code, item.id))
        return items

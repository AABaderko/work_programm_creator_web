"""Аттестации, отсортированные по номеру семестра."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.discipline import DisciplineControl, DisciplineSemester
from app.repositories.plan_base import PlanEntityRepository


class DisciplineControlRepository(PlanEntityRepository[DisciplineControl]):
    """CRUD аттестаций с упорядочиванием по семестру discipline_id."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            session,
            DisciplineControl,
            lambda discipline_id: DisciplineControl.discipline_id == discipline_id,
            DisciplineControl.id,
        )

    async def list_by_owner(
        self, discipline_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[DisciplineControl]:
        result = await self._session.execute(
            select(DisciplineControl)
            .join(
                DisciplineSemester,
                DisciplineControl.semester_id == DisciplineSemester.id,
            )
            .where(DisciplineControl.discipline_id == discipline_id)
            .order_by(DisciplineSemester.number, DisciplineControl.id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

"""Доступ к компетенциям учебного плана."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.competency import Competency
from app.repositories.plan_base import PlanEntityRepository


class CompetencyRepository(PlanEntityRepository[Competency]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            session,
            Competency,
            lambda plan_id: Competency.plan_id == plan_id,
            Competency.code,
        )

    async def get_by_code(self, plan_id: uuid.UUID, code: str) -> Competency | None:
        result = await self._session.execute(
            select(Competency).where(
                Competency.plan_id == plan_id,
                Competency.code == code,
            )
        )
        return result.scalar_one_or_none()

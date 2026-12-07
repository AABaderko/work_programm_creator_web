"""Доступ к группам и аудиториям учебного плана."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auditorium import Auditorium, AuditoriumGroup
from app.repositories.plan_base import PlanEntityRepository


class AuditoriumGroupRepository(PlanEntityRepository[AuditoriumGroup]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            session,
            AuditoriumGroup,
            lambda plan_id: AuditoriumGroup.plan_id == plan_id,
            AuditoriumGroup.position,
        )

    async def get_by_name(self, plan_id: uuid.UUID, name: str) -> AuditoriumGroup | None:
        result = await self._session.execute(
            select(AuditoriumGroup).where(AuditoriumGroup.plan_id == plan_id)
        )
        groups = list(result.scalars().all())
        folded = name.casefold()
        return next((group for group in groups if group.name.casefold() == folded), None)


class AuditoriumRepository(PlanEntityRepository[Auditorium]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            session,
            Auditorium,
            lambda plan_id: Auditorium.plan_id == plan_id,
            Auditorium.position,
        )

    async def next_num_order(self, plan_id: uuid.UUID) -> int:
        """Следующий порядковый номер аудитории в пределах плана."""
        result = await self._session.execute(
            select(Auditorium.num_order)
            .where(Auditorium.plan_id == plan_id)
            .order_by(Auditorium.num_order.desc())
            .limit(1)
        )
        latest = result.scalar_one_or_none()
        return 1 if latest is None else int(latest) + 1

"""Доступ к разделам учебного плана."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.plan_constants import BASE_SECTIONS
from app.models.plan_section import BaseSection, PlanSection
from app.repositories.plan_base import PlanEntityRepository


class BaseSectionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, section_id: int) -> BaseSection | None:
        result = await self._session.execute(
            select(BaseSection).where(BaseSection.id == section_id)
        )
        return result.scalar_one_or_none()

    async def list_all(self) -> list[BaseSection]:
        result = await self._session.execute(select(BaseSection))
        order = {section[0]: index for index, section in enumerate(BASE_SECTIONS)}
        return sorted(
            result.scalars().all(),
            key=lambda section: (order.get(section.id, len(order)), section.id),
        )

    async def count_children(self, section_id: int) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(BaseSection).where(BaseSection.parent_id == section_id)
        )
        return int(result.scalar_one())

    async def add(self, section: BaseSection) -> None:
        self._session.add(section)
        await self._session.commit()
        await self._session.refresh(section)

    async def delete(self, section: BaseSection) -> None:
        await self._session.delete(section)
        await self._session.commit()


class PlanSectionRepository(PlanEntityRepository[PlanSection]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            session,
            PlanSection,
            lambda plan_id: PlanSection.plan_id == plan_id,
            PlanSection.position,
        )

    async def list_by_owner(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[PlanSection]:
        result = await self._session.execute(
            select(PlanSection)
            .where(PlanSection.plan_id == owner_id)
            .order_by(PlanSection.position, PlanSection.number)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def add(self, entity: PlanSection) -> None:
        if not entity.position:
            result = await self._session.execute(
                select(func.max(PlanSection.position)).where(PlanSection.plan_id == entity.plan_id)
            )
            entity.position = (result.scalar_one() or 0) + 1
        await super().add(entity)

"""Доступ к таблице учебных планов."""

from __future__ import annotations

import uuid

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.educational_plan import EducationalPlan


class EducationalPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, plan_id: uuid.UUID) -> EducationalPlan | None:
        result = await self._session.execute(
            select(EducationalPlan).where(EducationalPlan.id == plan_id)
        )
        return result.scalar_one_or_none()

    def _conditions(
        self, search: str | None, group_name: str | None, include_archived: bool
    ) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = []
        if not include_archived:
            conditions.append(EducationalPlan.is_active.is_(True))
        if search:
            pattern = f"%{search}%"
            conditions.append(
                or_(
                    EducationalPlan.spec_code.ilike(pattern),
                    EducationalPlan.spec_name.ilike(pattern),
                    EducationalPlan.file_name.ilike(pattern),
                    EducationalPlan.group_name.ilike(pattern),
                )
            )
        if group_name:
            conditions.append(EducationalPlan.group_name == group_name)
        return conditions

    async def list_plans(
        self,
        search: str | None,
        group_name: str | None,
        skip: int,
        limit: int,
        include_archived: bool = False,
    ) -> list[EducationalPlan]:
        result = await self._session.execute(
            select(EducationalPlan)
            .where(*self._conditions(search, group_name, include_archived))
            .order_by(EducationalPlan.year_begin.desc(), EducationalPlan.file_name)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_plans(
        self, search: str | None, group_name: str | None, include_archived: bool = False
    ) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(EducationalPlan)
            .where(*self._conditions(search, group_name, include_archived))
        )
        return int(result.scalar_one())

    async def find_duplicate(self, values: dict[str, object]) -> EducationalPlan | None:
        """Найти текущую версию плана с теми же метаданными."""
        conditions: list[ColumnElement[bool]] = [EducationalPlan.is_active.is_(True)]
        for field, value in values.items():
            column = getattr(EducationalPlan, field)
            conditions.append(column.is_(None) if value is None else column == value)
        result = await self._session.execute(select(EducationalPlan).where(*conditions))
        return result.scalars().first()

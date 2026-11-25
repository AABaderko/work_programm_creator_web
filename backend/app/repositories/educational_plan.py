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

    def _conditions(self, search: str | None, group_name: str | None) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = []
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
        self, search: str | None, group_name: str | None, skip: int, limit: int
    ) -> list[EducationalPlan]:
        result = await self._session.execute(
            select(EducationalPlan)
            .where(*self._conditions(search, group_name))
            .order_by(EducationalPlan.year_begin.desc(), EducationalPlan.file_name)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_plans(self, search: str | None, group_name: str | None) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(EducationalPlan)
            .where(*self._conditions(search, group_name))
        )
        return int(result.scalar_one())

    async def exists_with_spec_code(self, spec_code: str) -> bool:
        result = await self._session.execute(
            select(EducationalPlan.id).where(EducationalPlan.spec_code == spec_code).limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def find_duplicate(self, values: dict[str, object]) -> EducationalPlan | None:
        """Найти план с теми же метаданными (включая год начала)."""
        conditions: list[ColumnElement[bool]] = []
        for field, value in values.items():
            column = getattr(EducationalPlan, field)
            conditions.append(column.is_(None) if value is None else column == value)
        result = await self._session.execute(select(EducationalPlan).where(*conditions))
        return result.scalars().first()

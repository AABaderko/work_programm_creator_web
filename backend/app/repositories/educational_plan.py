"""Доступ к таблице учебных планов."""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.selectable import Select

from app.models.educational_plan import EducationalPlan


class EducationalPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, plan_id: uuid.UUID) -> EducationalPlan | None:
        result = await self._session.execute(
            select(EducationalPlan).where(EducationalPlan.id == plan_id)
        )
        return result.scalar_one_or_none()

    def _filtered(
        self, search: str | None, group_name: str | None
    ) -> Select[tuple[EducationalPlan]]:
        query = select(EducationalPlan)
        if search:
            pattern = f"%{search}%"
            query = query.where(
                or_(
                    EducationalPlan.spec_code.ilike(pattern),
                    EducationalPlan.spec_name.ilike(pattern),
                    EducationalPlan.file_name.ilike(pattern),
                    EducationalPlan.group_name.ilike(pattern),
                )
            )
        if group_name:
            query = query.where(EducationalPlan.group_name == group_name)
        return query

    async def list_plans(
        self, search: str | None, group_name: str | None, skip: int, limit: int
    ) -> list[EducationalPlan]:
        result = await self._session.execute(
            self._filtered(search, group_name)
            .order_by(EducationalPlan.year_begin.desc(), EducationalPlan.file_name)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_plans(self, search: str | None, group_name: str | None) -> int:
        query = self._filtered(search, group_name).with_only_columns(func.count())
        result = await self._session.execute(query)
        return int(result.scalar_one())

    async def count_by_spec_code(self, spec_code: str) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(EducationalPlan)
            .where(EducationalPlan.spec_code == spec_code)
        )
        return int(result.scalar_one())

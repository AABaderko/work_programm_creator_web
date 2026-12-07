"""Доступ к таблице учебных планов."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, func, or_, select, update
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
        self, search: str | None, group_name: str | None, year_begin: int | None
    ) -> list[ColumnElement[bool]]:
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
        if year_begin is not None:
            conditions.append(EducationalPlan.year_begin == year_begin)
        return conditions

    async def list_plans(
        self,
        search: str | None,
        group_name: str | None,
        year_begin: int | None,
        skip: int,
        limit: int,
    ) -> list[EducationalPlan]:
        result = await self._session.execute(
            select(EducationalPlan)
            .where(*self._conditions(search, group_name, year_begin))
            .order_by(
                # Годы — по убыванию, специальности/группы — по возрастанию.
                EducationalPlan.year_begin.desc(),
                func.coalesce(EducationalPlan.group_name, "").asc(),
                EducationalPlan.file_name,
            )
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_plans(
        self, search: str | None, group_name: str | None, year_begin: int | None
    ) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(EducationalPlan)
            .where(*self._conditions(search, group_name, year_begin))
        )
        return int(result.scalar_one())

    async def list_years(self) -> list[int]:
        result = await self._session.execute(
            select(EducationalPlan.year_begin)
            .distinct()
            .order_by(EducationalPlan.year_begin.desc())
        )
        return [int(year) for year in result.scalars().all()]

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

    async def touch(self, plan_id: uuid.UUID, changed_at: datetime) -> None:
        """Обновить дату изменения плана в текущей транзакции."""
        await self._session.execute(
            update(EducationalPlan)
            .where(EducationalPlan.id == plan_id)
            .values(changed_at=changed_at)
            .execution_options(synchronize_session="fetch")
        )

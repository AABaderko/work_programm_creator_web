"""Репозиторий КТП."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.calendar_plan import CalendarPlan, CalendarPlanLesson, CalendarPlanSettings
from app.models.cmk import Cmk
from app.models.user import User
from app.models.work_program import WorkProgram

SETTINGS_ID = 1


class CalendarPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, plan_id: uuid.UUID) -> CalendarPlan | None:
        result = await self._session.execute(
            select(CalendarPlan)
            .where(CalendarPlan.id == plan_id)
            .options(
                selectinload(CalendarPlan.lessons),
                selectinload(CalendarPlan.work_program).selectinload(WorkProgram.discipline),
                selectinload(CalendarPlan.work_program).selectinload(WorkProgram.plan),
                selectinload(CalendarPlan.created_by)
                .selectinload(User.cmk)
                .selectinload(Cmk.chair),
                selectinload(CalendarPlan.docx_file),
                selectinload(CalendarPlan.pdf_file),
            )
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def list_all(
        self,
        *,
        work_program_id: uuid.UUID | None = None,
        only_own: bool = False,
        user_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 200,
    ) -> list[CalendarPlan]:
        stmt = select(CalendarPlan).options(
            selectinload(CalendarPlan.work_program).selectinload(WorkProgram.discipline),
            selectinload(CalendarPlan.work_program).selectinload(WorkProgram.plan),
            selectinload(CalendarPlan.created_by).selectinload(User.cmk).selectinload(Cmk.chair),
            selectinload(CalendarPlan.docx_file),
            selectinload(CalendarPlan.pdf_file),
        )
        if work_program_id is not None:
            stmt = stmt.where(CalendarPlan.work_program_id == work_program_id)
        if only_own and user_id is not None:
            stmt = stmt.where(CalendarPlan.created_by_id == user_id)
        stmt = stmt.order_by(CalendarPlan.updated_at.desc()).offset(skip).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count(
        self,
        *,
        work_program_id: uuid.UUID | None = None,
        only_own: bool = False,
        user_id: uuid.UUID | None = None,
    ) -> int:
        stmt = select(func.count()).select_from(CalendarPlan)
        if work_program_id is not None:
            stmt = stmt.where(CalendarPlan.work_program_id == work_program_id)
        if only_own and user_id is not None:
            stmt = stmt.where(CalendarPlan.created_by_id == user_id)
        result = await self._session.execute(stmt)
        return int(result.scalar_one())

    async def get_by_work_program_course(
        self, work_program_id: uuid.UUID, course: int
    ) -> CalendarPlan | None:
        result = await self._session.execute(
            select(CalendarPlan)
            .where(
                CalendarPlan.work_program_id == work_program_id,
                CalendarPlan.course == course,
            )
            .options(selectinload(CalendarPlan.lessons))
        )
        return result.scalar_one_or_none()

    async def get_lesson(
        self, plan_id: uuid.UUID, lesson_id: uuid.UUID
    ) -> CalendarPlanLesson | None:
        result = await self._session.execute(
            select(CalendarPlanLesson).where(
                CalendarPlanLesson.id == lesson_id,
                CalendarPlanLesson.plan_id == plan_id,
            )
        )
        return result.scalar_one_or_none()

    async def add(self, plan: CalendarPlan) -> None:
        self._session.add(plan)
        await self._session.flush()

    async def delete(self, plan: CalendarPlan) -> None:
        await self._session.delete(plan)
        await self._session.flush()

    async def get_settings(self) -> CalendarPlanSettings | None:
        result = await self._session.execute(
            select(CalendarPlanSettings).where(CalendarPlanSettings.id == SETTINGS_ID)
        )
        return result.scalar_one_or_none()

    async def save_settings(self, lesson_kinds: list[dict[str, Any]]) -> CalendarPlanSettings:
        settings = await self.get_settings()
        if settings is None:
            settings = CalendarPlanSettings(id=SETTINGS_ID, lesson_kinds=list(lesson_kinds))
            self._session.add(settings)
        else:
            settings.lesson_kinds = list(lesson_kinds)
        await self._session.commit()
        await self._session.refresh(settings)
        return settings

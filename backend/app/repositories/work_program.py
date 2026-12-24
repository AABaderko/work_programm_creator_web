"""Доступ к созданным рабочим программам."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cmk import Cmk
from app.models.discipline import Discipline
from app.models.user import User
from app.models.work_program import WorkProgram


class WorkProgramRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, work_program_id: uuid.UUID) -> WorkProgram | None:
        # ЦМК и её председатель нужны при формировании подписей (блок
        # «РАССМОТРЕНО»), а цепочка author -> cmk -> chair циклическая:
        # явно догружаем её, чтобы просмотр чужой программы другим
        # пользователем не упирался в ленивую загрузку вне greenlet.
        result = await self._session.execute(
            select(WorkProgram)
            .where(WorkProgram.id == work_program_id)
            .options(
                selectinload(WorkProgram.created_by).selectinload(User.cmk).selectinload(Cmk.chair)
            )
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def list_all(
        self,
        *,
        only_own: bool,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[WorkProgram]:
        statement = select(WorkProgram)
        if only_own:
            statement = statement.where(WorkProgram.created_by_id == user_id)
        statement = statement.join(Discipline, WorkProgram.discipline_id == Discipline.id)
        statement = statement.options(
            selectinload(WorkProgram.discipline).selectinload(Discipline.semesters),
            selectinload(WorkProgram.created_by),
            selectinload(WorkProgram.docx_file),
            selectinload(WorkProgram.pdf_file),
        )
        result = await self._session.execute(
            statement.order_by(
                # Годы — по убыванию, группы и дисциплины — по возрастанию.
                WorkProgram.year_begin.desc(),
                func.coalesce(WorkProgram.group_name, "").asc(),
                func.coalesce(Discipline.index, "").asc(),
                Discipline.position.asc(),
                Discipline.name.asc(),
                WorkProgram.created_at.desc(),
            )
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count(self, *, only_own: bool, user_id: uuid.UUID) -> int:
        statement = select(func.count()).select_from(WorkProgram)
        if only_own:
            statement = statement.where(WorkProgram.created_by_id == user_id)
        result = await self._session.execute(statement)
        return int(result.scalar_one())

    async def created_discipline_ids(self, plan_id: uuid.UUID) -> set[uuid.UUID]:
        """Дисциплины плана, для которых рабочая программа уже создана."""
        result = await self._session.execute(
            select(WorkProgram.discipline_id).where(WorkProgram.plan_id == plan_id)
        )
        return set(result.scalars().all())

    async def exists_for_discipline(self, plan_id: uuid.UUID, discipline_id: uuid.UUID) -> bool:
        result = await self._session.execute(
            select(WorkProgram.id).where(
                WorkProgram.plan_id == plan_id,
                WorkProgram.discipline_id == discipline_id,
            )
        )
        return result.scalar_one_or_none() is not None

    async def add(self, work_program: WorkProgram) -> None:
        self._session.add(work_program)
        await self._session.flush()

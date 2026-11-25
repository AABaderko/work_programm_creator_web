"""Практики, семестры практик и связи с компетенциями."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.practice import Practice, PracticeCompetency, PracticeSemester
from app.repositories.plan_base import PlanEntityRepository
from app.services.plan_base import PlanEntityService


class PracticeService(PlanEntityService[Practice]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session, Practice, lambda plan_id: Practice.plan_id == plan_id, Practice.name
        )
        super().__init__(session, Practice, repository, "Практика")


class PracticeSemesterService(PlanEntityService[PracticeSemester]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session,
            PracticeSemester,
            lambda practice_id: PracticeSemester.practice_id == practice_id,
            PracticeSemester.number,
        )
        super().__init__(session, PracticeSemester, repository, "Семестр практики")


class PracticeCompetencyService(PlanEntityService[PracticeCompetency]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session,
            PracticeCompetency,
            lambda practice_id: PracticeCompetency.practice_id == practice_id,
            PracticeCompetency.id,
        )
        super().__init__(session, PracticeCompetency, repository, "Компетенция практики")

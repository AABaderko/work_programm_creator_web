"""Дисциплины, семестры, аттестации и связи с компетенциями."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.discipline import (
    Discipline,
    DisciplineCompetency,
    DisciplineControl,
    DisciplineSemester,
)
from app.repositories.plan_base import PlanEntityRepository
from app.services.plan_base import PlanEntityService


class DisciplineService(PlanEntityService[Discipline]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session, Discipline, lambda plan_id: Discipline.plan_id == plan_id, Discipline.name
        )
        super().__init__(session, Discipline, repository, "Дисциплина")


class DisciplineSemesterService(PlanEntityService[DisciplineSemester]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session,
            DisciplineSemester,
            lambda discipline_id: DisciplineSemester.discipline_id == discipline_id,
            DisciplineSemester.number,
        )
        super().__init__(session, DisciplineSemester, repository, "Семестр дисциплины")


class DisciplineControlService(PlanEntityService[DisciplineControl]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session,
            DisciplineControl,
            lambda discipline_id: DisciplineControl.discipline_id == discipline_id,
            DisciplineControl.id,
        )
        super().__init__(session, DisciplineControl, repository, "Аттестация дисциплины")


class DisciplineCompetencyService(PlanEntityService[DisciplineCompetency]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session,
            DisciplineCompetency,
            lambda discipline_id: DisciplineCompetency.discipline_id == discipline_id,
            DisciplineCompetency.id,
        )
        super().__init__(session, DisciplineCompetency, repository, "Компетенция дисциплины")

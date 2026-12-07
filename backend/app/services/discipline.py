"""Дисциплины, семестры, аттестации и связи с компетенциями."""

from __future__ import annotations

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.discipline import (
    Discipline,
    DisciplineCompetency,
    DisciplineControl,
    DisciplineSemester,
)
from app.repositories.discipline_control import DisciplineControlRepository
from app.repositories.plan_base import ParentPlanIdResolver, PlanEntityRepository
from app.repositories.plan_competency_link import CompetencyLinkRepository
from app.services.plan_base import PlanEntityService


class DisciplineService(PlanEntityService[Discipline]):
    def __init__(self, session: AsyncSession) -> None:
        self._disciplines = PlanEntityRepository(
            session,
            Discipline,
            lambda plan_id: Discipline.plan_id == plan_id,
            Discipline.position,
            Discipline.position,
        )
        super().__init__(session, Discipline, self._disciplines, "Дисциплина")

    async def create_entity(self, payload: BaseModel) -> Discipline:
        data = payload.model_dump(exclude_unset=True)
        data["position"] = await self._disciplines.next_position(data["plan_id"])
        entity = Discipline(**data)
        await self._touch_plan(entity)
        await self._disciplines.add(entity)
        return entity


class DisciplineSemesterService(PlanEntityService[DisciplineSemester]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session,
            DisciplineSemester,
            lambda discipline_id: DisciplineSemester.discipline_id == discipline_id,
            DisciplineSemester.number,
            plan_id_resolver=ParentPlanIdResolver[DisciplineSemester](
                session, Discipline.id, Discipline.plan_id, "discipline_id"
            ),
        )
        super().__init__(session, DisciplineSemester, repository, "Семестр дисциплины")


class DisciplineControlService(PlanEntityService[DisciplineControl]):
    def __init__(self, session: AsyncSession) -> None:
        repository = DisciplineControlRepository(
            session,
            plan_id_resolver=ParentPlanIdResolver[DisciplineControl](
                session, Discipline.id, Discipline.plan_id, "discipline_id"
            ),
        )
        super().__init__(session, DisciplineControl, repository, "Аттестация дисциплины")


class DisciplineCompetencyService(PlanEntityService[DisciplineCompetency]):
    def __init__(self, session: AsyncSession) -> None:
        repository = CompetencyLinkRepository(
            session,
            DisciplineCompetency,
            lambda discipline_id: DisciplineCompetency.discipline_id == discipline_id,
            DisciplineCompetency.competency_id,
            plan_id_resolver=ParentPlanIdResolver[DisciplineCompetency](
                session, Discipline.id, Discipline.plan_id, "discipline_id"
            ),
        )
        super().__init__(session, DisciplineCompetency, repository, "Компетенция дисциплины")

"""Практики, семестры практик и связи с компетенциями."""

from __future__ import annotations

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.practice import Practice, PracticeCompetency, PracticeSemester
from app.repositories.plan_base import ParentPlanIdResolver, PlanEntityRepository
from app.repositories.plan_competency_link import CompetencyLinkRepository
from app.services.plan_base import PlanEntityService


class PracticeService(PlanEntityService[Practice]):
    def __init__(self, session: AsyncSession) -> None:
        self._practices = PlanEntityRepository(
            session,
            Practice,
            lambda plan_id: Practice.plan_id == plan_id,
            Practice.position,
            Practice.position,
        )
        super().__init__(session, Practice, self._practices, "Практика")

    async def create_entity(self, payload: BaseModel) -> Practice:
        data = payload.model_dump(exclude_unset=True)
        data["position"] = await self._practices.next_position(data["plan_id"])
        entity = Practice(**data)
        await self._touch_plan(entity)
        await self._practices.add(entity)
        return entity


class PracticeSemesterService(PlanEntityService[PracticeSemester]):
    def __init__(self, session: AsyncSession) -> None:
        repository = PlanEntityRepository(
            session,
            PracticeSemester,
            lambda practice_id: PracticeSemester.practice_id == practice_id,
            PracticeSemester.number,
            plan_id_resolver=ParentPlanIdResolver[PracticeSemester](
                session, Practice.id, Practice.plan_id, "practice_id"
            ),
        )
        super().__init__(session, PracticeSemester, repository, "Семестр практики")


class PracticeCompetencyService(PlanEntityService[PracticeCompetency]):
    def __init__(self, session: AsyncSession) -> None:
        repository = CompetencyLinkRepository(
            session,
            PracticeCompetency,
            lambda practice_id: PracticeCompetency.practice_id == practice_id,
            PracticeCompetency.competency_id,
            plan_id_resolver=ParentPlanIdResolver[PracticeCompetency](
                session, Practice.id, Practice.plan_id, "practice_id"
            ),
        )
        super().__init__(session, PracticeCompetency, repository, "Компетенция практики")

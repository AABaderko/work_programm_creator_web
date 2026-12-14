"""Дисциплины, семестры, аттестации и связи с компетенциями."""

from __future__ import annotations

import uuid

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ValidationError
from app.core.plan_constants import is_professional_training_section
from app.models.discipline import (
    Discipline,
    DisciplineCompetency,
    DisciplineControl,
    DisciplineSemester,
)
from app.models.plan_section import PlanSection
from app.repositories.discipline_control import DisciplineControlRepository
from app.repositories.plan_base import ParentPlanIdResolver, PlanEntityRepository
from app.repositories.plan_competency_link import CompetencyLinkRepository
from app.services.plan_base import PlanEntityService, _normalize

_VARIATIVE_ERROR = (
    "Вариативную часть можно задать только дисциплинам раздела "
    "«ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА» и его подразделов"
)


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
        await self._validate_variative(entity.section_id, entity.variative_hours)
        await self._touch_plan(entity)
        await self._disciplines.add(entity)
        return entity

    async def update_entity(self, entity_id: uuid.UUID, payload: BaseModel) -> Discipline:
        entity = await self.get_entity(entity_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(entity, key, _normalize(value))
        await self._validate_variative(entity.section_id, entity.variative_hours)
        await self._touch_plan(entity)
        await self._disciplines.add(entity)
        return entity

    async def _validate_variative(
        self, section_id: uuid.UUID | None, variative_hours: int | None
    ) -> None:
        """Вариативную часть можно задать только в разделах «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКИ»."""
        if variative_hours is None:
            return
        section = (
            await self._session.get(PlanSection, section_id) if section_id is not None else None
        )
        if section is None or not is_professional_training_section(
            section.number, section.group_code
        ):
            raise ValidationError(_VARIATIVE_ERROR)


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

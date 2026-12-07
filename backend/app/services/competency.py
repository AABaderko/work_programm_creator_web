"""Компетенции учебного плана."""

from __future__ import annotations

import uuid
from typing import cast

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.competency_text import normalize_competency_name
from app.core.exceptions import ConflictError, ValidationError
from app.models.competency import Competency
from app.repositories.competency import CompetencyRepository
from app.schemas.competency import CompetencyCreate, CompetencyUpdate
from app.services.plan_base import PlanEntityService


class CompetencyService(PlanEntityService[Competency]):
    def __init__(self, session: AsyncSession) -> None:
        self._competencies = CompetencyRepository(session)
        super().__init__(session, Competency, self._competencies, "Компетенция")

    async def create_entity(self, payload: BaseModel) -> Competency:
        data = cast(CompetencyCreate, payload)
        if await self._competencies.get_by_code(data.plan_id, data.code) is not None:
            raise ConflictError(f"Компетенция с кодом {data.code} уже есть в плане")
        name = normalize_competency_name(data.name)
        if not name:
            raise ValidationError("Наименование компетенции не должно состоять только из знаков")
        return await super().create_entity(data.model_copy(update={"name": name}))

    async def update_entity(self, entity_id: uuid.UUID, payload: BaseModel) -> Competency:
        data = cast(CompetencyUpdate, payload)
        entity = await self.get_entity(entity_id)
        if (
            data.code is not None
            and data.code != entity.code
            and await self._competencies.get_by_code(entity.plan_id, data.code) is not None
        ):
            raise ConflictError(f"Компетенция с кодом {data.code} уже есть в плане")
        if data.name is not None:
            name = normalize_competency_name(data.name)
            if not name:
                raise ValidationError(
                    "Наименование компетенции не должно состоять только из знаков"
                )
            payload = data.model_copy(update={"name": name})
        return await super().update_entity(entity_id, payload)

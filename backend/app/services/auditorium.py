"""Группы и аудитории учебного плана."""

from __future__ import annotations

import uuid
from typing import cast

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auditorium_text import normalize_auditorium_name
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.auditorium import Auditorium, AuditoriumGroup
from app.repositories.auditorium import AuditoriumGroupRepository, AuditoriumRepository
from app.schemas.auditorium import (
    AuditoriumCreate,
    AuditoriumGroupCreate,
    AuditoriumGroupUpdate,
    AuditoriumUpdate,
)
from app.services.plan_base import PlanEntityService


class AuditoriumGroupService(PlanEntityService[AuditoriumGroup]):
    def __init__(self, session: AsyncSession) -> None:
        self._groups = AuditoriumGroupRepository(session)
        super().__init__(session, AuditoriumGroup, self._groups, "Группа аудиторий")

    async def create_entity(self, payload: BaseModel) -> AuditoriumGroup:
        data = cast(AuditoriumGroupCreate, payload).model_dump()
        name = normalize_auditorium_name(data["name"])[0]
        if not name:
            raise ValidationError("Наименование группы не должно состоять только из знаков")
        plan_id = cast(uuid.UUID, data["plan_id"])
        if await self._groups.get_by_name(plan_id, name) is not None:
            raise ConflictError(f"Группа «{name}» уже есть в плане")
        data["name"] = name
        data["position"] = await self._groups.next_position(plan_id)
        entity = AuditoriumGroup(**data)
        await self._touch_plan(entity)
        await self._groups.add(entity)
        return entity

    async def update_entity(self, entity_id: uuid.UUID, payload: BaseModel) -> AuditoriumGroup:
        data = cast(AuditoriumGroupUpdate, payload)
        entity = await self.get_entity(entity_id)
        if data.name is not None:
            name = normalize_auditorium_name(data.name)[0]
            if not name:
                raise ValidationError("Наименование группы не должно состоять только из знаков")
            if name != entity.name and await self._groups.get_by_name(entity.plan_id, name):
                raise ConflictError(f"Группа «{name}» уже есть в плане")
            payload = data.model_copy(update={"name": name})
        return await super().update_entity(entity_id, payload)


class AuditoriumService(PlanEntityService[Auditorium]):
    def __init__(self, session: AsyncSession) -> None:
        self._auditoriums = AuditoriumRepository(session)
        self._groups = AuditoriumGroupRepository(session)
        super().__init__(session, Auditorium, self._auditoriums, "Аудитория")

    async def create_entity(self, payload: BaseModel) -> Auditorium:
        data = cast(AuditoriumCreate, payload).model_dump()
        group = await self._groups.get_by_id(cast(uuid.UUID, data["group_id"]))
        if group is None or group.plan_id != data["plan_id"]:
            raise NotFoundError("Указанная группа аудиторий не найдена в плане")
        name = normalize_auditorium_name(data["name"])[0]
        if not name:
            raise ValidationError("Наименование аудитории не должно состоять только из знаков")
        plan_id = cast(uuid.UUID, data["plan_id"])
        data["name"] = name
        data["num_order"] = await self._auditoriums.next_num_order(plan_id)
        data["position"] = await self._auditoriums.next_position(plan_id)
        entity = Auditorium(**data)
        await self._touch_plan(entity)
        await self._auditoriums.add(entity)
        return entity

    async def update_entity(self, entity_id: uuid.UUID, payload: BaseModel) -> Auditorium:
        data = cast(AuditoriumUpdate, payload)
        entity = await self.get_entity(entity_id)
        updates: dict[str, object] = {}
        if data.name is not None:
            name = normalize_auditorium_name(data.name)[0]
            if not name:
                raise ValidationError("Наименование аудитории не должно состоять только из знаков")
            updates["name"] = name
        if data.group_id is not None and data.group_id != entity.group_id:
            group = await self._groups.get_by_id(data.group_id)
            if group is None or group.plan_id != entity.plan_id:
                raise NotFoundError("Указанная группа аудиторий не найдена в плане")
            updates["group_id"] = data.group_id
        return await super().update_entity(entity_id, data.model_copy(update=updates))

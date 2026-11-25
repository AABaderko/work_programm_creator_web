"""Разделы: постоянный справочник и разделы учебного плана."""

from __future__ import annotations

import uuid
from typing import cast

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.plan_constants import BASE_SECTIONS
from app.models.plan_section import BaseSection, PlanSection
from app.repositories.plan_section import BaseSectionRepository, PlanSectionRepository
from app.schemas.plan_section import (
    BaseSectionCreate,
    BaseSectionUpdate,
    PlanSectionCreate,
    PlanSectionUpdate,
)
from app.services.plan_base import PlanEntityService


class BaseSectionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._sections = BaseSectionRepository(session)

    async def list_sections(self) -> list[BaseSection]:
        return await self._sections.list_all()

    async def get_section(self, section_id: int) -> BaseSection:
        section = await self._sections.get_by_id(section_id)
        if section is None:
            raise NotFoundError("Базовый раздел не найден")
        return section

    async def create_section(self, payload: BaseSectionCreate) -> BaseSection:
        if await self._sections.get_by_id(payload.id) is not None:
            raise ConflictError(f"Раздел с кодом {payload.id} уже существует")
        section = BaseSection(**payload.model_dump())
        await self._sections.add(section)
        return section

    async def update_section(self, section_id: int, payload: BaseSectionUpdate) -> BaseSection:
        section = await self.get_section(section_id)
        if payload.parent_id == section_id:
            raise ConflictError("Раздел не может быть собственным родителем")
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(section, key, value)
        await self._sections.add(section)
        return section

    async def delete_section(self, section_id: int) -> None:
        section = await self.get_section(section_id)
        if await self._sections.count_children(section_id) > 0:
            raise ConflictError("У раздела есть подразделы; удалите их сначала")
        result = await self._session.execute(
            select(PlanSection).where(PlanSection.group_code == section_id).limit(1)
        )
        if result.scalar_one_or_none() is not None:
            raise ConflictError("Раздел используется в учебных планах и не может быть удалён")
        await self._sections.delete(section)


class PlanSectionService(PlanEntityService[PlanSection]):
    def __init__(self, session: AsyncSession) -> None:
        self._repository = PlanSectionRepository(session)
        super().__init__(session, PlanSection, self._repository, "Раздел учебного плана")

    async def create_entity(self, payload: BaseModel) -> PlanSection:
        data = cast(PlanSectionCreate, payload)
        result = await self._session.execute(
            select(PlanSection).where(
                PlanSection.plan_id == data.plan_id,
                PlanSection.number == data.number,
            )
        )
        if result.scalar_one_or_none() is not None:
            raise ConflictError("Раздел с таким номером уже есть в учебном плане")
        return await super().create_entity(payload)

    async def update_entity(self, entity_id: uuid.UUID, payload: BaseModel) -> PlanSection:
        data = cast(PlanSectionUpdate, payload)
        section = await self.get_entity(entity_id)
        if data.number is not None and data.number != section.number:
            result = await self._session.execute(
                select(PlanSection).where(
                    PlanSection.plan_id == section.plan_id,
                    PlanSection.number == data.number,
                )
            )
            if result.scalar_one_or_none() is not None:
                raise ConflictError("Раздел с таким номером уже есть в учебном плане")
        return await super().update_entity(entity_id, payload)


async def seed_base_sections(session: AsyncSession) -> None:
    """Идемпотентное заполнение постоянного справочника разделов."""
    repository = BaseSectionRepository(session)
    existing = {section.id for section in await repository.list_all()}
    for section_id, name, code, parent_id in BASE_SECTIONS:
        if section_id not in existing:
            await repository.add(
                BaseSection(id=section_id, name=name, code=code, parent_id=parent_id)
            )

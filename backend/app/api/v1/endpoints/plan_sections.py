"""Разделы учебного плана и постоянный справочник разделов."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    BaseSectionServiceDep,
    PlanSectionServiceDep,
    require_permission,
)
from app.core.permissions import Permission
from app.models.plan_section import BaseSection, PlanSection
from app.schemas.plan_section import (
    BaseSectionCreate,
    BaseSectionRead,
    BaseSectionUpdate,
    PlanSectionCreate,
    PlanSectionList,
    PlanSectionRead,
    PlanSectionUpdate,
)

base_router = APIRouter(prefix="/base-sections", tags=["base-sections"])
router = APIRouter(prefix="/plan-sections", tags=["plan-sections"])

_READ = [Depends(require_permission(Permission.PLANS_READ))]
_MANAGE = [Depends(require_permission(Permission.PLANS_MANAGE))]
# Справочник базовых разделов — отдельное право: недоступен менеджерам.
_BASE_MANAGE = [Depends(require_permission(Permission.BASE_SECTIONS_MANAGE))]


@base_router.get(
    "",
    response_model=list[BaseSectionRead],
    summary="Базовые разделы",
    dependencies=_BASE_MANAGE,
)
async def list_base_sections(service: BaseSectionServiceDep) -> list[BaseSection]:
    return await service.list_sections()


@base_router.post(
    "",
    response_model=BaseSectionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать базовый раздел",
    dependencies=_BASE_MANAGE,
)
async def create_base_section(
    payload: BaseSectionCreate, service: BaseSectionServiceDep
) -> BaseSection:
    return await service.create_section(payload)


@base_router.patch(
    "/{section_id}",
    response_model=BaseSectionRead,
    summary="Редактировать базовый раздел",
    dependencies=_BASE_MANAGE,
)
async def update_base_section(
    section_id: int, payload: BaseSectionUpdate, service: BaseSectionServiceDep
) -> BaseSection:
    return await service.update_section(section_id, payload)


@base_router.delete(
    "/{section_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить базовый раздел",
    dependencies=_BASE_MANAGE,
)
async def delete_base_section(section_id: int, service: BaseSectionServiceDep) -> None:
    await service.delete_section(section_id)


@router.get(
    "",
    response_model=PlanSectionList,
    summary="Разделы учебного плана",
    dependencies=_READ,
)
async def list_plan_sections(
    service: PlanSectionServiceDep,
    plan_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> PlanSectionList:
    sections, total = await service.list_entities(plan_id, skip, limit)
    return PlanSectionList(
        items=[PlanSectionRead.model_validate(section) for section in sections], total=total
    )


@router.post(
    "",
    response_model=PlanSectionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать раздел учебного плана",
    dependencies=_MANAGE,
)
async def create_plan_section(
    payload: PlanSectionCreate, service: PlanSectionServiceDep
) -> PlanSection:
    return await service.create_entity(payload)


@router.patch(
    "/{section_id}",
    response_model=PlanSectionRead,
    summary="Редактировать раздел учебного плана",
    dependencies=_MANAGE,
)
async def update_plan_section(
    section_id: uuid.UUID, payload: PlanSectionUpdate, service: PlanSectionServiceDep
) -> PlanSection:
    return await service.update_entity(section_id, payload)


@router.delete(
    "/{section_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить раздел учебного плана",
    dependencies=_MANAGE,
)
async def delete_plan_section(section_id: uuid.UUID, service: PlanSectionServiceDep) -> None:
    await service.delete_entity(section_id)

"""Группы и аудитории учебного плана."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    AuditoriumGroupServiceDep,
    AuditoriumServiceDep,
    require_permission,
)
from app.core.permissions import Permission
from app.models.auditorium import Auditorium, AuditoriumGroup
from app.schemas.auditorium import (
    AuditoriumCreate,
    AuditoriumGroupCreate,
    AuditoriumGroupList,
    AuditoriumGroupRead,
    AuditoriumGroupUpdate,
    AuditoriumList,
    AuditoriumRead,
    AuditoriumUpdate,
)

groups_router = APIRouter(prefix="/auditorium-groups", tags=["auditoriums"])
router = APIRouter(prefix="/auditoriums", tags=["auditoriums"])
_READ = [Depends(require_permission(Permission.PLANS_READ))]
_MANAGE = [Depends(require_permission(Permission.PLANS_MANAGE))]


@groups_router.get(
    "",
    response_model=AuditoriumGroupList,
    summary="Группы аудиторий плана",
    dependencies=_READ,
)
async def list_auditorium_groups(
    service: AuditoriumGroupServiceDep,
    plan_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> AuditoriumGroupList:
    items, total = await service.list_entities(plan_id, skip, limit)
    return AuditoriumGroupList(
        items=[AuditoriumGroupRead.model_validate(group) for group in items], total=total
    )


@groups_router.post(
    "",
    response_model=AuditoriumGroupRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать группу аудиторий",
    dependencies=_MANAGE,
)
async def create_auditorium_group(
    payload: AuditoriumGroupCreate, service: AuditoriumGroupServiceDep
) -> AuditoriumGroup:
    return await service.create_entity(payload)


@groups_router.patch(
    "/{group_id}",
    response_model=AuditoriumGroupRead,
    summary="Редактировать группу аудиторий",
    dependencies=_MANAGE,
)
async def update_auditorium_group(
    group_id: uuid.UUID,
    payload: AuditoriumGroupUpdate,
    service: AuditoriumGroupServiceDep,
) -> AuditoriumGroup:
    return await service.update_entity(group_id, payload)


@groups_router.delete(
    "/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить группу аудиторий",
    dependencies=_MANAGE,
)
async def delete_auditorium_group(group_id: uuid.UUID, service: AuditoriumGroupServiceDep) -> None:
    await service.delete_entity(group_id)


@router.get(
    "",
    response_model=AuditoriumList,
    summary="Аудитории плана",
    dependencies=_READ,
)
async def list_auditoriums(
    service: AuditoriumServiceDep,
    plan_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
) -> AuditoriumList:
    items, total = await service.list_entities(plan_id, skip, limit)
    return AuditoriumList(
        items=[AuditoriumRead.model_validate(auditorium) for auditorium in items], total=total
    )


@router.post(
    "",
    response_model=AuditoriumRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить аудиторию",
    dependencies=_MANAGE,
)
async def create_auditorium(payload: AuditoriumCreate, service: AuditoriumServiceDep) -> Auditorium:
    return await service.create_entity(payload)


@router.patch(
    "/{auditorium_id}",
    response_model=AuditoriumRead,
    summary="Редактировать аудиторию",
    dependencies=_MANAGE,
)
async def update_auditorium(
    auditorium_id: uuid.UUID, payload: AuditoriumUpdate, service: AuditoriumServiceDep
) -> Auditorium:
    return await service.update_entity(auditorium_id, payload)


@router.delete(
    "/{auditorium_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить аудиторию",
    dependencies=_MANAGE,
)
async def delete_auditorium(auditorium_id: uuid.UUID, service: AuditoriumServiceDep) -> None:
    await service.delete_entity(auditorium_id)

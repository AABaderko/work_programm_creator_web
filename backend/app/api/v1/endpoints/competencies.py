"""Компетенции учебного плана."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CompetencyServiceDep, require_permission
from app.core.permissions import Permission
from app.models.competency import Competency
from app.schemas.competency import (
    CompetencyCreate,
    CompetencyList,
    CompetencyRead,
    CompetencyUpdate,
)

router = APIRouter(prefix="/competencies", tags=["competencies"])

_READ = [Depends(require_permission(Permission.PLANS_READ))]
_MANAGE = [Depends(require_permission(Permission.PLANS_MANAGE))]


@router.get("", response_model=CompetencyList, summary="Компетенции плана", dependencies=_READ)
async def list_competencies(
    service: CompetencyServiceDep,
    plan_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
) -> CompetencyList:
    items, total = await service.list_entities(plan_id, skip, limit)
    return CompetencyList(
        items=[CompetencyRead.model_validate(item) for item in items], total=total
    )


@router.post(
    "",
    response_model=CompetencyRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать компетенцию",
    dependencies=_MANAGE,
)
async def create_competency(payload: CompetencyCreate, service: CompetencyServiceDep) -> Competency:
    return await service.create_entity(payload)


@router.patch(
    "/{competency_id}",
    response_model=CompetencyRead,
    summary="Редактировать компетенцию",
    dependencies=_MANAGE,
)
async def update_competency(
    competency_id: uuid.UUID, payload: CompetencyUpdate, service: CompetencyServiceDep
) -> Competency:
    return await service.update_entity(competency_id, payload)


@router.delete(
    "/{competency_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить компетенцию",
    dependencies=_MANAGE,
)
async def delete_competency(competency_id: uuid.UUID, service: CompetencyServiceDep) -> None:
    await service.delete_entity(competency_id)

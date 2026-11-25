"""Учебные планы и загрузка файлов .osf/.onf."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.api.deps import EducationalPlanServiceDep, require_permission
from app.core.permissions import Permission
from app.models.educational_plan import EducationalPlan
from app.schemas.educational_plan import (
    EducationalPlanCreate,
    EducationalPlanList,
    EducationalPlanRead,
    EducationalPlanUpdate,
)

router = APIRouter(prefix="/educational-plans", tags=["educational-plans"])


@router.get(
    "",
    response_model=EducationalPlanList,
    summary="Список учебных планов",
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)
async def list_plans(
    service: EducationalPlanServiceDep,
    search: str | None = Query(default=None, max_length=200),
    group_name: str | None = Query(default=None, max_length=100),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    include_archived: bool = Query(default=False, description="Включить архивные версии"),
) -> EducationalPlanList:
    plans, total = await service.list_plans(search, group_name, skip, limit, include_archived)
    return EducationalPlanList(
        items=[EducationalPlanRead.model_validate(plan) for plan in plans], total=total
    )


@router.post(
    "",
    response_model=EducationalPlanRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать учебный план вручную",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def create_plan(
    payload: EducationalPlanCreate,
    service: EducationalPlanServiceDep,
) -> EducationalPlan:
    return await service.create_plan(payload)


@router.post(
    "/import",
    response_model=EducationalPlanRead,
    status_code=status.HTTP_201_CREATED,
    summary="Загрузить учебный план из файла .osf/.onf",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def import_plan(
    service: EducationalPlanServiceDep,
    file: UploadFile = File(...),
    group: str | None = Form(default=None, max_length=100),
    file_changed_at: datetime | None = Form(default=None),
    confirm_update: bool = Form(default=False),
) -> EducationalPlan:
    content = await file.read()
    return await service.import_file(
        file.filename or "plan.osf", content, group, file_changed_at, confirm_update
    )


@router.get(
    "/{plan_id}",
    response_model=EducationalPlanRead,
    summary="Получить учебный план",
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)
async def get_plan(plan_id: uuid.UUID, service: EducationalPlanServiceDep) -> EducationalPlan:
    return await service.get_plan(plan_id)


@router.patch(
    "/{plan_id}",
    response_model=EducationalPlanRead,
    summary="Редактировать учебный план",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def update_plan(
    plan_id: uuid.UUID, payload: EducationalPlanUpdate, service: EducationalPlanServiceDep
) -> EducationalPlan:
    return await service.update_plan(plan_id, payload)


@router.delete(
    "/{plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить учебный план",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def delete_plan(plan_id: uuid.UUID, service: EducationalPlanServiceDep) -> None:
    await service.delete_plan(plan_id)

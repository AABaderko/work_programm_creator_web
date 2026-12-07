"""Учебные планы и загрузка файлов .osf/.onf."""

from __future__ import annotations

import uuid
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status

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
    year_begin: int | None = Query(default=None, ge=1900, le=2100),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> EducationalPlanList:
    plans, total = await service.list_plans(search, group_name, year_begin, skip, limit)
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
    confirm_update: bool = Form(default=False),
) -> EducationalPlan:
    content = await file.read()
    return await service.import_file(
        file.filename or "plan.osf",
        content,
        group,
        confirm_update,
        file.content_type,
    )


@router.get(
    "/years",
    response_model=list[int],
    summary="Годы начала подготовки в учебных планах",
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)
async def list_plan_years(service: EducationalPlanServiceDep) -> list[int]:
    return await service.list_years()


@router.get(
    "/{plan_id}",
    response_model=EducationalPlanRead,
    summary="Получить учебный план",
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)
async def get_plan(plan_id: uuid.UUID, service: EducationalPlanServiceDep) -> EducationalPlan:
    return await service.get_plan(plan_id)


@router.get(
    "/{plan_id}/file",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
    summary="Скачать загруженный файл учебного плана",
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)
async def download_plan_file(plan_id: uuid.UUID, service: EducationalPlanServiceDep) -> Response:
    stored_file, content = await service.get_plan_file(plan_id)
    return Response(
        content=content,
        media_type=stored_file.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=utf-8''"
            + quote(stored_file.original_name)
        },
    )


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

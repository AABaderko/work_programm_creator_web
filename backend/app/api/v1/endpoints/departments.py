"""Справочник отделений."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status

from app.api.deps import DepartmentServiceDep, require_permission
from app.core.permissions import Permission
from app.models.department import Department
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentUpdate

router = APIRouter(prefix="/departments", tags=["departments"])


@router.get(
    "",
    response_model=list[DepartmentRead],
    summary="Список отделений",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_READ))],
)
async def list_departments(service: DepartmentServiceDep) -> list[Department]:
    return await service.list_departments()


@router.post(
    "",
    response_model=DepartmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать отделение",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def create_department(payload: DepartmentCreate, service: DepartmentServiceDep) -> Department:
    return await service.create_department(payload)


@router.patch(
    "/{department_id}",
    response_model=DepartmentRead,
    summary="Обновить отделение",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def update_department(
    department_id: uuid.UUID, payload: DepartmentUpdate, service: DepartmentServiceDep
) -> Department:
    return await service.update_department(department_id, payload)


@router.delete(
    "/{department_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить отделение",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def delete_department(department_id: uuid.UUID, service: DepartmentServiceDep) -> None:
    await service.delete_department(department_id)

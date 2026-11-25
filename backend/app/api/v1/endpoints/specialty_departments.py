"""Коды специальностей и назначение отделений."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.api.deps import SpecialtyDepartmentServiceDep, require_permission
from app.core.permissions import Permission
from app.models.specialty_department import SpecialtyDepartment
from app.schemas.specialty_department import (
    SpecialtyDepartmentList,
    SpecialtyDepartmentRead,
    SpecialtyDepartmentUpdate,
)

router = APIRouter(prefix="/specialty-departments", tags=["specialty-departments"])


@router.get(
    "",
    response_model=SpecialtyDepartmentList,
    summary="Список кодов специальностей",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_READ))],
)
async def list_specialties(service: SpecialtyDepartmentServiceDep) -> SpecialtyDepartmentList:
    items = await service.list_specialties()
    return SpecialtyDepartmentList(
        items=[SpecialtyDepartmentRead.model_validate(item) for item in items], total=len(items)
    )


@router.patch(
    "/{specialty_id}",
    response_model=SpecialtyDepartmentRead,
    summary="Назначить отделение коду специальности",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def assign_department(
    specialty_id: uuid.UUID,
    payload: SpecialtyDepartmentUpdate,
    service: SpecialtyDepartmentServiceDep,
) -> SpecialtyDepartment:
    return await service.assign_department(specialty_id, payload)

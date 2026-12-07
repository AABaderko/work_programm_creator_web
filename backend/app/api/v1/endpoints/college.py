"""Профиль образовательной организации."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import CollegeProfileServiceDep, require_permission
from app.core.permissions import Permission
from app.models.college_profile import CollegeProfile
from app.schemas.college_profile import CollegeProfileRead, CollegeProfileUpdate

router = APIRouter(prefix="/college", tags=["college"])


@router.get(
    "",
    response_model=CollegeProfileRead,
    summary="Получить реквизиты образовательной организации",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_READ))],
)
async def get_college_profile(service: CollegeProfileServiceDep) -> CollegeProfile:
    return await service.get_profile()


@router.put(
    "",
    response_model=CollegeProfileRead,
    summary="Обновить реквизиты образовательной организации",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def update_college_profile(
    payload: CollegeProfileUpdate,
    service: CollegeProfileServiceDep,
) -> CollegeProfile:
    return await service.update_profile(payload)

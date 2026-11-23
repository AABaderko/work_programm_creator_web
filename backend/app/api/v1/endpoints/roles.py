"""Справочники ролей и прав."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import RoleServiceDep, require_permission
from app.core.permissions import Permission
from app.models.role import Role
from app.schemas.role import PermissionRead, RoleRead

router = APIRouter(tags=["roles"])


@router.get(
    "/roles",
    response_model=list[RoleRead],
    summary="Список ролей",
    dependencies=[Depends(require_permission(Permission.ROLES_READ))],
)
async def list_roles(service: RoleServiceDep) -> list[Role]:
    return await service.list_roles()


@router.get(
    "/permissions",
    response_model=list[PermissionRead],
    summary="Список прав доступа",
    dependencies=[Depends(require_permission(Permission.ROLES_READ))],
)
async def list_permissions(service: RoleServiceDep) -> list[PermissionRead]:
    return service.list_permissions()

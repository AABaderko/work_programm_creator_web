"""Общие зависимости API: авторизация, права, сервисы."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from fastapi_users import FastAPIUsers
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.permissions import Permission
from app.core.security import auth_backend
from app.db.session import get_async_session
from app.models.user import User
from app.repositories.user import UserRepository
from app.services.auth import UserManager, get_user_manager
from app.services.cmk import CmkService
from app.services.department import DepartmentService
from app.services.position import PositionService
from app.services.role import RoleService
from app.services.user import UserService

fastapi_users = FastAPIUsers[User, uuid.UUID](
    get_user_manager,
    [auth_backend],
)

_base_current_active_user = fastapi_users.current_user(active=True)


async def current_active_user(
    user: Annotated[User, Depends(_base_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> User:
    """Текущий активный пользователь с загруженными связями для сериализации."""
    loaded = await UserRepository(session).get_by_id(user.id)
    if loaded is None:
        raise NotFoundError("Пользователь не найден")
    return loaded


CurrentUser = Annotated[User, Depends(current_active_user)]


def require_permission(permission: Permission) -> Callable[[User], Awaitable[User]]:
    """Зависимость, проверяющая право текущего пользователя."""

    async def check_permission(user: CurrentUser) -> User:
        if user.is_superuser or permission.value in user.role.permissions:
            return user
        raise ForbiddenError(f"Требуется право: {permission.value}")

    return check_permission


async def get_user_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user_manager: Annotated[UserManager, Depends(get_user_manager)],
) -> UserService:
    return UserService(session=session, user_manager=user_manager)


async def get_role_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> RoleService:
    return RoleService(session)


async def get_position_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> PositionService:
    return PositionService(session)


async def get_cmk_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> CmkService:
    return CmkService(session)


async def get_department_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> DepartmentService:
    return DepartmentService(session)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
RoleServiceDep = Annotated[RoleService, Depends(get_role_service)]
PositionServiceDep = Annotated[PositionService, Depends(get_position_service)]
CmkServiceDep = Annotated[CmkService, Depends(get_cmk_service)]
DepartmentServiceDep = Annotated[DepartmentService, Depends(get_department_service)]

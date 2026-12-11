"""Управление пользователями: только валидация и вызовы сервиса."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from pydantic import UUID4

from app.api.deps import CurrentUser, UserServiceDep, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.user import (
    ChangePasswordRequest,
    UserCreate,
    UserList,
    UserRead,
    UserSelfUpdate,
    UserUpdate,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead, summary="Текущий пользователь")
async def read_current_user(user: CurrentUser) -> User:
    return user


@router.patch("/me", response_model=UserRead, summary="Обновить собственный профиль")
async def update_current_user(
    payload: UserSelfUpdate,
    user: CurrentUser,
    service: UserServiceDep,
) -> User:
    return await service.update_self(user, payload)


@router.post(
    "/me/password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Сменить собственный пароль",
)
async def change_own_password(
    payload: ChangePasswordRequest,
    user: CurrentUser,
    service: UserServiceDep,
) -> None:
    await service.change_password(user, payload)


@router.get(
    "",
    response_model=UserList,
    summary="Список пользователей",
    dependencies=[Depends(require_permission(Permission.USERS_READ))],
)
async def list_users(
    service: UserServiceDep,
    search: str | None = Query(default=None, max_length=100, description="Логин, email или ФИО"),
    role_id: UUID4 | None = Query(default=None, description="Фильтр по роли"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> UserList:
    users, total = await service.list_users(search=search, role_id=role_id, skip=skip, limit=limit)
    return UserList(
        items=[UserRead.model_validate(user) for user in users],
        total=total,
    )


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать пользователя",
    dependencies=[Depends(require_permission(Permission.USERS_CREATE))],
)
async def create_user(payload: UserCreate, service: UserServiceDep) -> User:
    return await service.create_user(payload)


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="Получить пользователя",
    dependencies=[Depends(require_permission(Permission.USERS_READ))],
)
async def get_user(user_id: uuid.UUID, service: UserServiceDep) -> User:
    return await service.get_user(user_id)


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    summary="Обновить пользователя",
    dependencies=[Depends(require_permission(Permission.USERS_UPDATE))],
)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    service: UserServiceDep,
    actor: CurrentUser,
) -> User:
    return await service.update_user(user_id, payload, actor_id=actor.id)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить пользователя",
    dependencies=[Depends(require_permission(Permission.USERS_DELETE))],
)
async def delete_user(
    user_id: uuid.UUID,
    service: UserServiceDep,
    actor: CurrentUser,
) -> None:
    await service.delete_user(user_id, actor_id=actor.id)

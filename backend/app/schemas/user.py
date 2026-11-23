from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi_users import schemas as users_schemas
from pydantic import UUID4, ConfigDict, Field

from app.schemas.common import Page
from app.schemas.role import RoleRead

LoginStr = Annotated[
    str,
    Field(
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_.-]+$",
        examples=["ivanov"],
        description="Логин: латиница, цифры, точка, дефис, подчёркивание",
    ),
]
PasswordStr = Annotated[
    str,
    Field(min_length=8, max_length=128, description="Пароль (минимум 8 символов)"),
]


class UserCreate(users_schemas.BaseUserCreate):
    """Создание пользователя администратором."""

    login: LoginStr
    password: PasswordStr
    role_id: UUID4 = Field(description="Идентификатор роли")
    # Привилегии выдаются только через роль, напрямую выставить нельзя.
    is_superuser: Literal[False] | None = False


class UserUpdate(users_schemas.BaseUserUpdate):
    """Частичное обновление пользователя администратором."""

    login: LoginStr | None = None
    password: PasswordStr | None = None
    role_id: UUID4 | None = None
    is_superuser: Literal[False] | None = None


class UserSelfUpdate(users_schemas.BaseUserUpdate):
    """Обновление собственного профиля: email и пароль."""

    password: PasswordStr | None = None


class UserRead(users_schemas.BaseUser[uuid.UUID]):
    """Публичное представление пользователя."""

    login: str
    role: RoleRead
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserList(Page[UserRead]):
    """Постраничный список пользователей."""

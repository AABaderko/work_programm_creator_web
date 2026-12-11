from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi_users import schemas as users_schemas
from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.cmk import CmkRead
from app.schemas.common import Page
from app.schemas.position import PositionRead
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
FullNameStr = Annotated[
    str,
    Field(min_length=1, max_length=200, examples=["Иванов Иван Иванович"], description="ФИО"),
]


class UserCreate(users_schemas.BaseUserCreate):
    """Создание пользователя администратором."""

    login: LoginStr
    full_name: FullNameStr
    password: PasswordStr
    role_id: UUID4 = Field(description="Идентификатор роли")
    position_id: UUID4 | None = Field(default=None, description="Должность")
    cmk_id: UUID4 | None = Field(default=None, description="ЦМК (обязательна для преподавателя)")
    # Привилегии выдаются только через роль, напрямую выставить нельзя.
    is_superuser: Literal[False] | None = False


class UserUpdate(users_schemas.BaseUserUpdate):
    """Частичное обновление пользователя администратором."""

    login: LoginStr | None = None
    full_name: FullNameStr | None = None
    password: PasswordStr | None = None
    role_id: UUID4 | None = None
    position_id: UUID4 | None = None
    cmk_id: UUID4 | None = None
    is_superuser: Literal[False] | None = None


class UserSelfUpdate(users_schemas.BaseUserUpdate):
    """Обновление собственного профиля: ФИО, email и пароль."""

    full_name: FullNameStr | None = None
    password: PasswordStr | None = None


class ChangePasswordRequest(BaseModel):
    """Смена пароля пользователем: с проверкой текущего пароля."""

    current_password: str = Field(min_length=1, max_length=128, description="Текущий пароль")
    new_password: PasswordStr


class UserRead(users_schemas.BaseUser[uuid.UUID]):
    """Публичное представление пользователя."""

    login: str
    full_name: str
    role: RoleRead
    position: PositionRead | None
    cmk: CmkRead | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserList(Page[UserRead]):
    """Постраничный список пользователей."""

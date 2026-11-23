"""Pydantic-схемы данных. Одна сущность — один модуль."""

from app.schemas.common import Page
from app.schemas.role import PermissionRead, RoleRead
from app.schemas.user import UserCreate, UserList, UserRead, UserSelfUpdate, UserUpdate

__all__ = [
    "Page",
    "PermissionRead",
    "RoleRead",
    "UserCreate",
    "UserList",
    "UserRead",
    "UserSelfUpdate",
    "UserUpdate",
]

"""Pydantic-схемы сущностей. Одна сущность — один модуль."""

from app.schemas.cmk import CmkCreate, CmkRead, CmkUpdate
from app.schemas.common import Page, UserShortRead
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentUpdate
from app.schemas.position import PositionCreate, PositionRead, PositionUpdate
from app.schemas.role import PermissionRead, RoleRead
from app.schemas.user import UserCreate, UserList, UserRead, UserSelfUpdate, UserUpdate

__all__ = [
    "CmkCreate",
    "CmkRead",
    "CmkUpdate",
    "DepartmentCreate",
    "DepartmentRead",
    "DepartmentUpdate",
    "Page",
    "PermissionRead",
    "PositionCreate",
    "PositionRead",
    "PositionUpdate",
    "RoleRead",
    "UserCreate",
    "UserList",
    "UserRead",
    "UserSelfUpdate",
    "UserShortRead",
    "UserUpdate",
]

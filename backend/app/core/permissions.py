from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Permission(StrEnum):
    """Права доступа. Хранятся у роли в виде списка строк."""

    USERS_READ = "users:read"
    USERS_CREATE = "users:create"
    USERS_UPDATE = "users:update"
    USERS_DELETE = "users:delete"
    ROLES_READ = "roles:read"


ALL_PERMISSIONS: list[str] = [permission.value for permission in Permission]

PERMISSION_DESCRIPTIONS: dict[str, str] = {
    Permission.USERS_READ.value: "Просмотр пользователей",
    Permission.USERS_CREATE.value: "Создание пользователей",
    Permission.USERS_UPDATE.value: "Редактирование пользователей",
    Permission.USERS_DELETE.value: "Удаление пользователей",
    Permission.ROLES_READ.value: "Просмотр ролей и прав",
}


@dataclass(frozen=True, slots=True)
class RoleDefinition:
    code: str
    name: str
    description: str
    permissions: list[str] = field(default_factory=list)


# Системные роли, создаются при старте приложения (идемпотентно).
SYSTEM_ROLES: tuple[RoleDefinition, ...] = (
    RoleDefinition(
        code="admin",
        name="Администратор",
        description="Полный доступ, включая управление пользователями и ролями",
        permissions=ALL_PERMISSIONS.copy(),
    ),
    RoleDefinition(
        code="manager",
        name="Менеджер",
        description="Просмотр пользователей и справочника ролей",
        permissions=[Permission.USERS_READ.value, Permission.ROLES_READ.value],
    ),
    RoleDefinition(
        code="user",
        name="Пользователь",
        description="Базовый доступ к приложению",
        permissions=[Permission.ROLES_READ.value],
    ),
)

ADMIN_ROLE_CODE = "admin"
DEFAULT_ROLE_CODE = "user"

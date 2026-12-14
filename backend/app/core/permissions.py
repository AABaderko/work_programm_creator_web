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
    DIRECTORIES_READ = "directories:read"
    DIRECTORIES_MANAGE = "directories:manage"
    PLANS_READ = "plans:read"
    PLANS_MANAGE = "plans:manage"
    APPEARANCE_MANAGE = "appearance:manage"
    COLLEGE_MANAGE = "college:manage"
    AI_MANAGE = "ai:manage"
    BASE_SECTIONS_MANAGE = "base_sections:manage"
    FEEDBACK_MANAGE = "feedback:manage"


ALL_PERMISSIONS: list[str] = [permission.value for permission in Permission]

PERMISSION_DESCRIPTIONS: dict[str, str] = {
    Permission.USERS_READ.value: "Просмотр пользователей",
    Permission.USERS_CREATE.value: "Создание пользователей",
    Permission.USERS_UPDATE.value: "Редактирование пользователей",
    Permission.USERS_DELETE.value: "Удаление пользователей",
    Permission.ROLES_READ.value: "Просмотр ролей и прав",
    Permission.DIRECTORIES_READ.value: "Просмотр справочников (должности, ЦМК, отделения)",
    Permission.DIRECTORIES_MANAGE.value: "Управление справочниками (должности, ЦМК, отделения)",
    Permission.PLANS_READ.value: "Просмотр учебных планов и их справочников",
    Permission.PLANS_MANAGE.value: "Управление учебными планами и их справочниками",
    Permission.APPEARANCE_MANAGE.value: ("Управление названием сайта, логотипом и favicon"),
    Permission.COLLEGE_MANAGE.value: "Управление реквизитами образовательной организации",
    Permission.AI_MANAGE.value: "Управление настройками ИИ",
    Permission.BASE_SECTIONS_MANAGE.value: "Управление базовыми разделами учебных планов",
    Permission.FEEDBACK_MANAGE.value: "Ответы на обращения пользователей",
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
        description="Просмотр пользователей, управление справочниками и учебными планами",
        permissions=[
            Permission.USERS_READ.value,
            Permission.ROLES_READ.value,
            Permission.DIRECTORIES_READ.value,
            Permission.DIRECTORIES_MANAGE.value,
            Permission.PLANS_READ.value,
            Permission.PLANS_MANAGE.value,
        ],
    ),
    RoleDefinition(
        code="user",
        name="Пользователь",
        description="Просмотр учебных планов без возможности изменения",
        permissions=[Permission.PLANS_READ.value],
    ),
)

ADMIN_ROLE_CODE = "admin"
DEFAULT_ROLE_CODE = "user"

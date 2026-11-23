from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field


class RoleRead(BaseModel):
    """Роль с набором прав."""

    id: UUID4
    code: str = Field(description="Машинное имя роли, например admin")
    name: str = Field(description="Отображаемое имя роли")
    description: str | None = None
    permissions: list[str] = Field(description="Список прав роли")
    is_system: bool = Field(description="Системную роль нельзя удалить")

    model_config = ConfigDict(from_attributes=True)


class PermissionRead(BaseModel):
    """Описание права доступа для UI."""

    code: str
    description: str

from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import DirectoryCodeStr, DirectoryNameStr, UserShortRead


class DepartmentRead(BaseModel):
    """Отделение. Заведующий может быть не назначен."""

    id: UUID4
    code: str
    name: str
    head: UserShortRead | None = Field(description="Заведующий отделением")
    is_system: bool = Field(description="Системное отделение нельзя удалить")

    model_config = ConfigDict(from_attributes=True)


class DepartmentCreate(BaseModel):
    """Создание отделения."""

    code: DirectoryCodeStr
    name: DirectoryNameStr
    head_id: UUID4 | None = Field(default=None, description="Заведующий отделением")


class DepartmentUpdate(BaseModel):
    """Обновление отделения. Переданный null очищает значение."""

    code: DirectoryCodeStr | None = None
    name: DirectoryNameStr | None = None
    head_id: UUID4 | None = None

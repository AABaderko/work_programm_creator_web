from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import DirectoryCodeStr, DirectoryNameStr, UserShortRead
from app.schemas.department import DepartmentRead


class CmkRead(BaseModel):
    """Цикловая методическая комиссия."""

    id: UUID4
    code: str
    name: str
    chair: UserShortRead | None = Field(description="Председатель ЦМК")
    department: DepartmentRead | None = Field(description="Отделение, к которому относится ЦМК")
    is_system: bool = Field(description="Системную ЦМК нельзя удалить")

    model_config = ConfigDict(from_attributes=True)


class CmkCreate(BaseModel):
    """Создание ЦМК."""

    code: DirectoryCodeStr
    name: DirectoryNameStr
    chair_id: UUID4 | None = Field(default=None, description="Председатель ЦМК")
    department_id: UUID4 | None = Field(default=None, description="Отделение")


class CmkUpdate(BaseModel):
    """Обновление ЦМК. Переданный null очищает значение."""

    code: DirectoryCodeStr | None = None
    name: DirectoryNameStr | None = None
    chair_id: UUID4 | None = None
    department_id: UUID4 | None = None

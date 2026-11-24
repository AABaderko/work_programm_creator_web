from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import DirectoryCodeStr, DirectoryNameStr


class PositionRead(BaseModel):
    """Должность."""

    id: UUID4
    code: str
    name: str
    is_system: bool = Field(description="Системную должность нельзя удалить")

    model_config = ConfigDict(from_attributes=True)


class PositionCreate(BaseModel):
    """Создание должности."""

    code: DirectoryCodeStr
    name: DirectoryNameStr


class PositionUpdate(BaseModel):
    """Обновление должности."""

    code: DirectoryCodeStr | None = None
    name: DirectoryNameStr | None = None

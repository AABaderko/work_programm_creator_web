from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import DirectoryCodeStr, DirectoryNameStr, UserShortRead


class CmkRead(BaseModel):
    """Цикловая методическая комиссия."""

    id: UUID4
    code: str
    name: str
    chair: UserShortRead | None = Field(description="Председатель ЦМК")
    is_system: bool = Field(description="Системная запись защищена от удаления на уровне логики")

    model_config = ConfigDict(from_attributes=True)


class CmkCreate(BaseModel):
    """Создание ЦМК."""

    code: DirectoryCodeStr
    name: DirectoryNameStr
    chair_id: UUID4 | None = Field(default=None, description="Председатель ЦМК")


class CmkUpdate(BaseModel):
    """Обновление ЦМК. Переданный null очищает значение."""

    code: DirectoryCodeStr | None = None
    name: DirectoryNameStr | None = None
    chair_id: UUID4 | None = None

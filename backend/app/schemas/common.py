from __future__ import annotations

from typing import Annotated

from pydantic import UUID4, BaseModel, ConfigDict, Field

DirectoryCodeStr = Annotated[
    str,
    Field(
        min_length=2,
        max_length=50,
        pattern=r"^[a-zA-Zа-яА-ЯёЁ0-9_-]+$",
        description="Краткое наименование (код)",
    ),
]
DirectoryNameStr = Annotated[
    str, Field(min_length=1, max_length=150, description="Полное наименование")
]


class Page[T](BaseModel):
    """Стандартный ответ со списком и общим количеством."""

    items: list[T]
    total: int

    model_config = ConfigDict(from_attributes=True)


class UserShortRead(BaseModel):
    """Краткое представление пользователя для ссылок (председатель, заведующий).

    `short_name` — краткая запись «Фамилия И.О.».
    """

    id: UUID4
    login: str
    short_name: str

    model_config = ConfigDict(from_attributes=True)

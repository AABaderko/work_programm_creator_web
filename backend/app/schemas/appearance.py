"""Настройки внешнего вида сайта: схемы API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ThemeName = Annotated[
    Literal["default", "blue", "teal", "violet", "amber", "rose"],
    Field(description="Имя цветовой палитры"),
]

SiteNameStr = Annotated[
    str,
    Field(
        min_length=1,
        max_length=100,
        description="Название сайта в шапке и заголовке вкладки браузера",
    ),
]


class SiteAppearanceRead(BaseModel):
    """Текущие настройки внешнего вида сайта."""

    theme: ThemeName
    site_name: str
    logo_backdrop: bool
    logo_file_id: uuid.UUID | None
    favicon_file_id: uuid.UUID | None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SiteAppearanceUpdate(BaseModel):
    """Палитра, название сайта и подложка логотипа."""

    theme: ThemeName
    site_name: SiteNameStr
    logo_backdrop: bool = Field(default=True, description="Подложка (рамка/фон) под логотипом")


ThemeMode = Annotated[
    Literal["system", "light", "dark"],
    Field(description="Режим темы: system — следовать теме системы/браузера"),
]


class UserAppearanceRead(BaseModel):
    """Личные настройки внешнего вида пользователя."""

    # None — используется тема сайта по умолчанию.
    theme: ThemeName | None
    mode: ThemeMode
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserAppearanceUpdate(BaseModel):
    """Личная палитра и режим темы (светлая/тёмная/системная)."""

    theme: ThemeName | None = Field(
        default=None,
        description="Личная палитра; None — тема сайта по умолчанию",
    )
    mode: ThemeMode = Field(
        default="system",
        description="Режим темы: system — следовать теме системы/браузера",
    )

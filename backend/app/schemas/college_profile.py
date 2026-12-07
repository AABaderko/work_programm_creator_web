"""Профиль образовательной организации: схемы API."""

from __future__ import annotations

from datetime import datetime

from pydantic import UUID4, BaseModel, ConfigDict, Field


class CollegeProfileUpdate(BaseModel):
    """Реквизиты организации, которые заполняет пользователь."""

    ministry_name: str = Field(max_length=255)
    organization_name: str = Field(max_length=500)
    organization_short_name: str = Field(max_length=255)

    model_config = ConfigDict(from_attributes=True)


class CollegeProfileRead(BaseModel):
    """Профиль организации для раздела «Колледж»."""

    id: UUID4
    ministry_name: str
    organization_name: str
    organization_short_name: str
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


__all__ = ["CollegeProfileRead", "CollegeProfileUpdate"]

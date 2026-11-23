from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Page[T](BaseModel):
    """Стандартный ответ со списком и общим количеством."""

    items: list[T]
    total: int

    model_config = ConfigDict(from_attributes=True)

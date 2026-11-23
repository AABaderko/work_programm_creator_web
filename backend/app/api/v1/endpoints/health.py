"""Проверка доступности сервиса."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health", summary="Проверка доступности API")
async def health() -> dict[str, str]:
    return {"status": "ok"}

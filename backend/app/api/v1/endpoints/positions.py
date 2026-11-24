"""Справочник должностей."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status

from app.api.deps import PositionServiceDep, require_permission
from app.core.permissions import Permission
from app.models.position import Position
from app.schemas.position import PositionCreate, PositionRead, PositionUpdate

router = APIRouter(prefix="/positions", tags=["positions"])


@router.get(
    "",
    response_model=list[PositionRead],
    summary="Список должностей",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_READ))],
)
async def list_positions(service: PositionServiceDep) -> list[Position]:
    return await service.list_positions()


@router.post(
    "",
    response_model=PositionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать должность",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def create_position(payload: PositionCreate, service: PositionServiceDep) -> Position:
    return await service.create_position(payload)


@router.patch(
    "/{position_id}",
    response_model=PositionRead,
    summary="Обновить должность",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def update_position(
    position_id: uuid.UUID, payload: PositionUpdate, service: PositionServiceDep
) -> Position:
    return await service.update_position(position_id, payload)


@router.delete(
    "/{position_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить должность",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def delete_position(position_id: uuid.UUID, service: PositionServiceDep) -> None:
    await service.delete_position(position_id)

"""Справочник ЦМК (цикловых методических комиссий)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status

from app.api.deps import CmkServiceDep, require_permission
from app.core.permissions import Permission
from app.models.cmk import Cmk
from app.schemas.cmk import CmkCreate, CmkRead, CmkUpdate

router = APIRouter(prefix="/cmks", tags=["cmks"])


@router.get(
    "",
    response_model=list[CmkRead],
    summary="Список ЦМК",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_READ))],
)
async def list_cmks(service: CmkServiceDep) -> list[Cmk]:
    return await service.list_cmks()


@router.post(
    "",
    response_model=CmkRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать ЦМК",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def create_cmk(payload: CmkCreate, service: CmkServiceDep) -> Cmk:
    return await service.create_cmk(payload)


@router.patch(
    "/{cmk_id}",
    response_model=CmkRead,
    summary="Обновить ЦМК",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def update_cmk(cmk_id: uuid.UUID, payload: CmkUpdate, service: CmkServiceDep) -> Cmk:
    return await service.update_cmk(cmk_id, payload)


@router.delete(
    "/{cmk_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить ЦМК",
    dependencies=[Depends(require_permission(Permission.DIRECTORIES_MANAGE))],
)
async def delete_cmk(cmk_id: uuid.UUID, service: CmkServiceDep) -> None:
    await service.delete_cmk(cmk_id)

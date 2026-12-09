"""Справочник печатных и электронных изданий."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, PublicationServiceDep, require_permission
from app.core.permissions import Permission
from app.schemas.publication import (
    PublicationCreate,
    PublicationList,
    PublicationRead,
    PublicationUpdate,
)

router = APIRouter(
    prefix="/publications",
    tags=["publications"],
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)


@router.get(
    "",
    response_model=PublicationList,
    summary="Список источников справочника изданий",
)
async def list_publications(
    service: PublicationServiceDep,
    search: str | None = Query(default=None, max_length=200),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> PublicationList:
    items, total = await service.list_read(search=search, skip=skip, limit=limit)
    return PublicationList(items=items, total=total)


@router.post(
    "",
    response_model=PublicationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить источник в справочник изданий",
)
async def create_publication(
    payload: PublicationCreate,
    service: PublicationServiceDep,
    user: CurrentUser,
) -> PublicationRead:
    return await service.create_publication(payload, user)


@router.patch(
    "/{publication_id}",
    response_model=PublicationRead,
    summary="Изменить источник",
)
async def update_publication(
    publication_id: uuid.UUID,
    payload: PublicationUpdate,
    service: PublicationServiceDep,
    user: CurrentUser,
) -> PublicationRead:
    return await service.update_publication(publication_id, payload, user)


@router.delete(
    "/{publication_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить источник",
)
async def delete_publication(
    publication_id: uuid.UUID,
    service: PublicationServiceDep,
    user: CurrentUser,
) -> None:
    await service.delete_publication(publication_id, user)

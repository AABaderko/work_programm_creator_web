"""Настройки внешнего вида сайта: палитра и логотип."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Response, UploadFile

from app.api.deps import (
    CurrentUser,
    SiteAppearanceServiceDep,
    UserAppearanceServiceDep,
    require_permission,
)
from app.core.permissions import Permission
from app.models.site_appearance import SiteAppearance
from app.schemas.appearance import (
    SiteAppearanceRead,
    SiteAppearanceUpdate,
    UserAppearanceRead,
    UserAppearanceUpdate,
)

router = APIRouter(prefix="/appearance", tags=["appearance"])


@router.get(
    "/me",
    response_model=UserAppearanceRead,
    summary="Личные настройки внешнего вида текущего пользователя",
)
async def get_my_appearance(
    user: CurrentUser,
    service: UserAppearanceServiceDep,
) -> UserAppearanceRead:
    appearance = await service.get_for_user(user)
    return UserAppearanceRead.model_validate(appearance)


@router.put(
    "/me",
    response_model=UserAppearanceRead,
    summary="Выбрать личную палитру и режим темы (светлая/тёмная/системная)",
)
async def update_my_appearance(
    payload: UserAppearanceUpdate,
    user: CurrentUser,
    service: UserAppearanceServiceDep,
) -> UserAppearanceRead:
    appearance = await service.update_for_user(user, payload)
    return UserAppearanceRead.model_validate(appearance)


@router.get(
    "",
    response_model=SiteAppearanceRead,
    summary="Настройки внешнего вида сайта",
)
async def get_appearance(service: SiteAppearanceServiceDep) -> SiteAppearance:
    return await service.get_appearance()


@router.put(
    "",
    response_model=SiteAppearanceRead,
    summary="Выбрать цветовую палитру и название сайта",
    dependencies=[Depends(require_permission(Permission.APPEARANCE_MANAGE))],
)
async def update_appearance(
    payload: SiteAppearanceUpdate,
    service: SiteAppearanceServiceDep,
) -> SiteAppearance:
    return await service.update_theme(payload)


@router.get(
    "/logo",
    response_class=Response,
    responses={200: {"content": {"image/*": {}}}},
    summary="Получить логотип сайта",
)
async def get_logo(service: SiteAppearanceServiceDep) -> Response:
    stored_file, content = await service.get_logo()
    return Response(
        content=content,
        media_type=stored_file.content_type or "application/octet-stream",
    )


@router.post(
    "/logo",
    response_model=SiteAppearanceRead,
    summary="Загрузить логотип сайта",
    dependencies=[Depends(require_permission(Permission.APPEARANCE_MANAGE))],
)
async def upload_logo(
    service: SiteAppearanceServiceDep,
    file: UploadFile = File(...),
) -> SiteAppearance:
    content = await file.read()
    return await service.set_logo(content, file.filename or "logo", file.content_type)


@router.delete(
    "/logo",
    response_model=SiteAppearanceRead,
    summary="Удалить логотип сайта",
    dependencies=[Depends(require_permission(Permission.APPEARANCE_MANAGE))],
)
async def delete_logo(service: SiteAppearanceServiceDep) -> SiteAppearance:
    return await service.remove_logo()


@router.get(
    "/favicon",
    response_class=Response,
    responses={200: {"content": {"image/*": {}}}},
    summary="Получить favicon сайта",
)
async def get_favicon(service: SiteAppearanceServiceDep) -> Response:
    stored_file, content = await service.get_favicon()
    return Response(
        content=content,
        media_type=stored_file.content_type or "application/octet-stream",
    )


@router.post(
    "/favicon",
    response_model=SiteAppearanceRead,
    summary="Загрузить favicon сайта",
    dependencies=[Depends(require_permission(Permission.APPEARANCE_MANAGE))],
)
async def upload_favicon(
    service: SiteAppearanceServiceDep,
    file: UploadFile = File(...),
) -> SiteAppearance:
    content = await file.read()
    return await service.set_favicon(content, file.filename or "favicon", file.content_type)


@router.delete(
    "/favicon",
    response_model=SiteAppearanceRead,
    summary="Удалить favicon сайта",
    dependencies=[Depends(require_permission(Permission.APPEARANCE_MANAGE))],
)
async def delete_favicon(service: SiteAppearanceServiceDep) -> SiteAppearance:
    return await service.remove_favicon()

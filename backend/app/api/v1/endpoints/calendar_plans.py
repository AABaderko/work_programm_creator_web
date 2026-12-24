"""Эндпойнты календарно-тематических планов (КТП)."""

from __future__ import annotations

import uuid
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import CalendarPlanServiceDep, CurrentUser, require_permission
from app.core.permissions import Permission
from app.schemas.calendar_plan import (
    CalendarPlanCreate,
    CalendarPlanDetail,
    CalendarPlanList,
    CalendarPlanRead,
    CalendarPlanSettingsRead,
    CalendarPlanSettingsUpdate,
    CalendarPlanUpdate,
    LessonCreatePayload,
    LessonMovePayload,
    LessonPartialUpdate,
    LessonSplitPayload,
    LessonWrite,
)

router = APIRouter(
    prefix="/calendar-plans",
    tags=["calendar-plans"],
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)


@router.get("/settings", response_model=CalendarPlanSettingsRead, summary="Настройки КТП")
async def get_calendar_plan_settings(service: CalendarPlanServiceDep) -> CalendarPlanSettingsRead:
    return await service.get_settings()


@router.put(
    "/settings",
    response_model=CalendarPlanSettingsRead,
    summary="Обновить настройки КТП",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def update_calendar_plan_settings(
    payload: CalendarPlanSettingsUpdate,
    service: CalendarPlanServiceDep,
) -> CalendarPlanSettingsRead:
    return await service.update_settings(payload.lesson_kinds)


@router.get("", response_model=CalendarPlanList, summary="Список КТП")
async def list_calendar_plans(
    service: CalendarPlanServiceDep,
    user: CurrentUser,
    work_program_id: uuid.UUID | None = Query(default=None),
    only_own: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> CalendarPlanList:
    return await service.list_plans(
        work_program_id=work_program_id,
        only_own=only_own,
        user_id=user.id,
        skip=skip,
        limit=limit,
    )


@router.get("/{plan_id}", response_model=CalendarPlanDetail, summary="КТП по идентификатору")
async def get_calendar_plan(
    plan_id: uuid.UUID, service: CalendarPlanServiceDep
) -> CalendarPlanDetail:
    return await service.get_detail(plan_id)


@router.post(
    "",
    response_model=list[CalendarPlanRead],
    summary="Создать КТП на основе готовой рабочей программы",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def create_calendar_plan(
    payload: CalendarPlanCreate,
    service: CalendarPlanServiceDep,
    user: CurrentUser,
) -> list[CalendarPlanRead]:
    return await service.create_from_work_program(
        work_program_id=payload.work_program_id,
        course=payload.course,
        user=user,
    )


@router.patch(
    "/{plan_id}",
    response_model=CalendarPlanRead,
    summary="Обновить настройки титула КТП",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def update_calendar_plan(
    plan_id: uuid.UUID,
    payload: CalendarPlanUpdate,
    service: CalendarPlanServiceDep,
) -> CalendarPlanRead:
    return await service.update(plan_id, payload)


@router.patch(
    "/{plan_id}/lessons/{lesson_id}",
    response_model=CalendarPlanDetail,
    summary="Обновить занятие КТП (автосохранение)",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def update_calendar_plan_lesson(
    plan_id: uuid.UUID,
    lesson_id: uuid.UUID,
    payload: LessonPartialUpdate,
    service: CalendarPlanServiceDep,
) -> CalendarPlanDetail:
    return await service.update_lesson(plan_id, lesson_id, payload)


@router.post(
    "/{plan_id}/lessons",
    response_model=CalendarPlanDetail,
    summary="Добавить занятие в тему КТП",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def create_calendar_plan_lesson(
    plan_id: uuid.UUID,
    payload: LessonCreatePayload,
    service: CalendarPlanServiceDep,
) -> CalendarPlanDetail:
    return await service.create_lesson(plan_id, payload)


@router.post(
    "/{plan_id}/lessons/{lesson_id}/split",
    response_model=CalendarPlanDetail,
    summary="Разбить занятие КТП на две строки",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def split_calendar_plan_lesson(
    plan_id: uuid.UUID,
    lesson_id: uuid.UUID,
    payload: LessonSplitPayload,
    service: CalendarPlanServiceDep,
) -> CalendarPlanDetail:
    return await service.split_lesson(plan_id, lesson_id, payload)


@router.delete(
    "/{plan_id}/lessons/{lesson_id}",
    response_model=CalendarPlanDetail,
    summary="Удалить занятие КТП",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def delete_calendar_plan_lesson(
    plan_id: uuid.UUID,
    lesson_id: uuid.UUID,
    service: CalendarPlanServiceDep,
) -> CalendarPlanDetail:
    return await service.delete_lesson(plan_id, lesson_id)


@router.post(
    "/{plan_id}/lessons/{lesson_id}/move",
    response_model=CalendarPlanDetail,
    summary="Переместить занятие вверх/вниз в пределах темы",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def move_calendar_plan_lesson(
    plan_id: uuid.UUID,
    lesson_id: uuid.UUID,
    payload: LessonMovePayload,
    service: CalendarPlanServiceDep,
) -> CalendarPlanDetail:
    return await service.move_lesson(plan_id, lesson_id, payload)


@router.put(
    "/{plan_id}/lessons",
    response_model=CalendarPlanDetail,
    summary="Заменить список занятий КТП",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def replace_calendar_plan_lessons(
    plan_id: uuid.UUID,
    lessons: list[LessonWrite],
    service: CalendarPlanServiceDep,
) -> CalendarPlanDetail:
    return await service.replace_lessons(plan_id, lessons)


@router.post(
    "/{plan_id}/generate",
    response_model=CalendarPlanRead,
    summary="Сформировать документ КТП",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def generate_calendar_plan(
    plan_id: uuid.UUID, service: CalendarPlanServiceDep
) -> CalendarPlanRead:
    return await service.generate(plan_id)


@router.get(
    "/{plan_id}/file/{kind}",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
    summary="Скачать DOCX/PDF КТП или открыть для просмотра (inline=1)",
)
async def download_calendar_plan_file(
    plan_id: uuid.UUID,
    kind: str,
    service: CalendarPlanServiceDep,
    inline: bool = Query(default=False),
) -> Response:
    if kind not in ("docx", "pdf"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Файл не найден")
    stored_file, content = await service.get_file(plan_id, kind)
    disposition = "inline" if inline else "attachment"
    return Response(
        content=content,
        media_type=stored_file.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": f"{disposition}; filename*=utf-8''"
            + quote(stored_file.original_name)
        },
    )


@router.delete(
    "/{plan_id}",
    status_code=204,
    summary="Удалить КТП",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def delete_calendar_plan(plan_id: uuid.UUID, service: CalendarPlanServiceDep) -> Response:
    await service.delete(plan_id)
    return Response(status_code=204)

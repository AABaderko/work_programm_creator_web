"""Обратная связь: отправка обращений и ответы администраторов."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, FeedbackServiceDep, require_permission
from app.core.permissions import Permission
from app.schemas.feedback import (
    FeedbackCreate,
    FeedbackList,
    FeedbackRead,
    FeedbackReplyCreate,
    FeedbackStatus,
    FeedbackType,
    FeedbackUnreadCount,
)

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post(
    "",
    response_model=FeedbackRead,
    status_code=status.HTTP_201_CREATED,
    summary="Отправить обращение в обратную связь",
)
async def create_feedback(
    payload: FeedbackCreate,
    service: FeedbackServiceDep,
    user: CurrentUser,
) -> FeedbackRead:
    return await service.create_feedback(payload, user)


@router.get(
    "/mine",
    response_model=FeedbackList,
    summary="Мои обращения и ответы администратора",
)
async def list_my_feedback(
    service: FeedbackServiceDep,
    user: CurrentUser,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> FeedbackList:
    items, total = await service.list_mine(user, skip=skip, limit=limit)
    return FeedbackList(items=items, total=total)


@router.get(
    "/unread-count",
    response_model=FeedbackUnreadCount,
    summary="Количество непрочитанных ответов пользователя",
)
async def get_unread_count(
    service: FeedbackServiceDep,
    user: CurrentUser,
) -> FeedbackUnreadCount:
    return FeedbackUnreadCount(count=await service.count_unread(user))


@router.post(
    "/{feedback_id}/read",
    response_model=FeedbackRead,
    summary="Отметить ответ администратора прочитанным",
)
async def mark_feedback_read(
    feedback_id: uuid.UUID,
    service: FeedbackServiceDep,
    user: CurrentUser,
) -> FeedbackRead:
    return await service.mark_read(feedback_id, user)


@router.get(
    "",
    response_model=FeedbackList,
    dependencies=[Depends(require_permission(Permission.FEEDBACK_MANAGE))],
    summary="Все обращения пользователей (только администраторы)",
)
async def list_feedback(
    service: FeedbackServiceDep,
    status_filter: FeedbackStatus | None = Query(default=None, alias="status"),
    type_filter: FeedbackType | None = Query(default=None, alias="type"),
    search: str | None = Query(default=None, max_length=200),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> FeedbackList:
    normalized_search = search.strip() if search else None
    items, total = await service.list_all(
        status=status_filter,
        feedback_type=type_filter,
        search=normalized_search or None,
        skip=skip,
        limit=limit,
    )
    return FeedbackList(items=items, total=total)


@router.post(
    "/{feedback_id}/reply",
    response_model=FeedbackRead,
    dependencies=[Depends(require_permission(Permission.FEEDBACK_MANAGE))],
    summary="Ответить на обращение (только администраторы)",
)
async def reply_to_feedback(
    feedback_id: uuid.UUID,
    payload: FeedbackReplyCreate,
    service: FeedbackServiceDep,
    user: CurrentUser,
) -> FeedbackRead:
    return await service.reply(feedback_id, payload, user)

"""Бизнес-логика обратной связи."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.feedback import Feedback
from app.models.user import User
from app.repositories.feedback import FeedbackRepository
from app.schemas.feedback import (
    FeedbackCreate,
    FeedbackRead,
    FeedbackReplyCreate,
)


class FeedbackService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._feedback = FeedbackRepository(session)

    async def create_feedback(self, payload: FeedbackCreate, user: User) -> FeedbackRead:
        feedback = Feedback(
            user_id=user.id,
            type=payload.type,
            page_url=payload.page_url,
            page_title=payload.page_title,
            message=payload.message,
            error_details=payload.error_details,
            status="new",
        )
        await self._feedback.add(feedback)
        await self._session.commit()
        return self.to_read(await self.get_feedback(feedback.id))

    async def list_mine(
        self, user: User, *, skip: int, limit: int
    ) -> tuple[list[FeedbackRead], int]:
        items, total = await self._feedback.list_for_user(user.id, skip=skip, limit=limit)
        return [self.to_read(item) for item in items], total

    async def list_all(
        self,
        *,
        status: str | None,
        feedback_type: str | None,
        search: str | None,
        skip: int,
        limit: int,
    ) -> tuple[list[FeedbackRead], int]:
        items, total = await self._feedback.list_all(
            status=status,
            feedback_type=feedback_type,
            search=search,
            skip=skip,
            limit=limit,
        )
        return [self.to_read(item) for item in items], total

    async def reply(
        self, feedback_id: uuid.UUID, payload: FeedbackReplyCreate, admin: User
    ) -> FeedbackRead:
        feedback = await self.get_feedback(feedback_id)
        feedback.admin_reply = payload.reply
        feedback.status = "answered"
        feedback.replied_by = admin
        feedback.replied_by_id = admin.id
        feedback.replied_at = datetime.now(UTC)
        # Новый ответ снова требует внимания пользователя.
        feedback.user_read_at = None
        await self._session.commit()
        return self.to_read(await self.get_feedback(feedback.id))

    async def mark_read(self, feedback_id: uuid.UUID, user: User) -> FeedbackRead:
        feedback = await self.get_feedback(feedback_id)
        if feedback.user_id != user.id:
            # Не раскрываем существование чужого обращения.
            raise NotFoundError("Обращение не найдено")
        if feedback.status == "answered" and feedback.user_read_at is None:
            feedback.user_read_at = datetime.now(UTC)
            await self._session.commit()
        return self.to_read(await self.get_feedback(feedback.id))

    async def count_unread(self, user: User) -> int:
        return await self._feedback.count_unread_replies(user.id)

    async def get_feedback(self, feedback_id: uuid.UUID) -> Feedback:
        feedback = await self._feedback.get_by_id(feedback_id)
        if feedback is None:
            raise NotFoundError("Обращение не найдено")
        return feedback

    def to_read(self, feedback: Feedback) -> FeedbackRead:
        return FeedbackRead.model_validate(feedback)

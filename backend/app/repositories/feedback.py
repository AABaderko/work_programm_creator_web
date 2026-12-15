"""Доступ к обращениям пользователей и счётчику непрочитанных ответов."""

from __future__ import annotations

import uuid

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback import Feedback
from app.models.user import User


class FeedbackRepository:
    """Запросы к таблице обращений обратной связи."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, feedback: Feedback) -> None:
        self._session.add(feedback)
        await self._session.flush()

    async def get_by_id(self, feedback_id: uuid.UUID) -> Feedback | None:
        result = await self._session.execute(select(Feedback).where(Feedback.id == feedback_id))
        return result.scalar_one_or_none()

    async def list_for_user(
        self, user_id: uuid.UUID, *, skip: int, limit: int
    ) -> tuple[list[Feedback], int]:
        return await self._list([Feedback.user_id == user_id], skip=skip, limit=limit)

    async def list_all(
        self,
        *,
        status: str | None,
        feedback_type: str | None,
        search: str | None,
        skip: int,
        limit: int,
    ) -> tuple[list[Feedback], int]:
        conditions: list[ColumnElement[bool]] = []
        if status is not None:
            conditions.append(Feedback.status == status)
        if feedback_type is not None:
            conditions.append(Feedback.type == feedback_type)
        if search:
            pattern = f"%{search}%"
            conditions.append(
                or_(
                    Feedback.message.ilike(pattern),
                    Feedback.page_url.ilike(pattern),
                    Feedback.page_title.ilike(pattern),
                    User.last_name.ilike(pattern),
                    User.first_name.ilike(pattern),
                    User.patronymic.ilike(pattern),
                    User.login.ilike(pattern),
                )
            )
        return await self._list(conditions, skip=skip, limit=limit)

    async def count_unread_replies(self, user_id: uuid.UUID) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(Feedback)
            .where(
                Feedback.user_id == user_id,
                Feedback.status == "answered",
                Feedback.user_read_at.is_(None),
            )
        )
        return int(result.scalar_one())

    async def _list(
        self, conditions: list[ColumnElement[bool]], *, skip: int, limit: int
    ) -> tuple[list[Feedback], int]:
        statement = select(Feedback).join(User, Feedback.user_id == User.id)
        count_statement = (
            select(func.count()).select_from(Feedback).join(User, Feedback.user_id == User.id)
        )
        for condition in conditions:
            statement = statement.where(condition)
            count_statement = count_statement.where(condition)
        ordered = statement.order_by(Feedback.created_at.desc(), Feedback.id.desc())
        items = list(
            (await self._session.execute(ordered.offset(skip).limit(limit))).scalars().all()
        )
        total = int((await self._session.execute(count_statement)).scalar_one())
        return items, total

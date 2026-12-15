from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cmk import Cmk
from app.models.user import User

# Циклические связи (пользователь <-> ЦМК) загружаем явными опциями:
# mapper-level eager loading обрывается на цикле.
_USER_LOAD_OPTIONS = (
    selectinload(User.role),
    selectinload(User.position),
    selectinload(User.cmk).selectinload(Cmk.chair),
)


def _like_pattern(value: str) -> str:
    """Экранирует спецсимволы LIKE, чтобы поиск был буквальным."""
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class UserRepository:
    """Доступ к таблице пользователей. Без бизнес-логики.

    Колонки базовой таблицы fastapi-users (id, email, is_superuser) объявлены
    в ней обычными типами ради совместимости с UserProtocol, поэтому в SQL-выражениях
    обращаемся к ним через User.__table__.c, а не как к атрибутам модели.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        result = await self._session.execute(
            select(User).options(*_USER_LOAD_OPTIONS).where(User.__table__.c.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_login(self, login: str) -> User | None:
        statement = select(User).where(func.lower(User.login) == login.lower())
        result = await self._session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(func.lower(User.__table__.c.email) == email.lower())
        result = await self._session.execute(statement)
        return result.scalar_one_or_none()

    def _filtered(
        self,
        *,
        search: str | None,
        role_id: uuid.UUID | None,
    ) -> Select[tuple[User]]:
        statement = select(User)
        if search:
            pattern = _like_pattern(search)
            statement = statement.where(
                or_(
                    User.login.ilike(pattern, escape="\\"),
                    User.__table__.c.email.ilike(pattern, escape="\\"),
                    User.last_name.ilike(pattern, escape="\\"),
                    User.first_name.ilike(pattern, escape="\\"),
                    User.patronymic.ilike(pattern, escape="\\"),
                )
            )
        if role_id is not None:
            statement = statement.where(User.role_id == role_id)
        return statement

    async def list(
        self,
        *,
        search: str | None = None,
        role_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[User]:
        statement = (
            self._filtered(search=search, role_id=role_id)
            .options(*_USER_LOAD_OPTIONS)
            .order_by(User.created_at.desc(), User.login.asc())
            .offset(skip)
            .limit(limit)
        )
        result = await self._session.execute(statement)
        return list(result.scalars().unique().all())

    async def count(
        self,
        *,
        search: str | None = None,
        role_id: uuid.UUID | None = None,
    ) -> int:
        statement = select(func.count()).select_from(
            self._filtered(search=search, role_id=role_id).subquery()
        )
        result = await self._session.execute(statement)
        return int(result.scalar_one())

    async def list_by_position_id(self, position_id: uuid.UUID) -> Sequence[User]:
        """Пользователи с заданной должностью (например, хранитель должности в шаблоне)."""
        result = await self._session.execute(
            select(User)
            .options(*_USER_LOAD_OPTIONS)
            .where(User.position_id == position_id)
            .order_by(User.last_name.asc(), User.first_name.asc(), User.login.asc())
        )
        return list(result.scalars().unique().all())

    async def count_superusers(self) -> int:
        statement = (
            select(func.count()).select_from(User).where(User.__table__.c.is_superuser.is_(True))
        )
        result = await self._session.execute(statement)
        return int(result.scalar_one())

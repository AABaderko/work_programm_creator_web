"""Интеграция fastapi-users: менеджер пользователей и вход по логину."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_users import BaseUserManager, exceptions
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_async_session
from app.models.user import User
from app.repositories.user import UserRepository

settings = get_settings()


class UserManager(BaseUserManager[User, uuid.UUID]):
    """Управление пользователями через fastapi-users."""

    reset_password_token_secret = settings.secret_key
    verification_token_secret = settings.secret_key

    user_db: SQLAlchemyUserDatabase[User, uuid.UUID]

    def __init__(self, user_db: SQLAlchemyUserDatabase[User, uuid.UUID]) -> None:
        super().__init__(user_db)

    def parse_id(self, value: object) -> uuid.UUID:
        try:
            return uuid.UUID(str(value))
        except (ValueError, AttributeError, TypeError) as exc:
            raise exceptions.InvalidID() from exc

    async def get_by_login(self, login: str) -> User | None:
        return await UserRepository(self.user_db.session).get_by_login(login)

    async def authenticate(self, credentials: OAuth2PasswordRequestForm) -> User | None:
        """Аутентификация по логину (вместо email по умолчанию)."""
        user = await self.get_by_login(credentials.username)
        if user is None:
            return None

        is_valid, updated_hash = self.password_helper.verify_and_update(
            credentials.password, user.hashed_password
        )
        if not is_valid:
            return None

        if updated_hash is not None:
            user = await self.user_db.update(user, {"hashed_password": updated_hash})

        return user


async def get_user_manager(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> AsyncIterator[UserManager]:
    """Зависимость fastapi-users с сессией текущего запроса."""
    user_db: SQLAlchemyUserDatabase[User, uuid.UUID] = SQLAlchemyUserDatabase(session, User)
    yield UserManager(user_db)


UserManagerDependency = Annotated[UserManager, Depends(get_user_manager)]

__all__ = ["UserManager", "UserManagerDependency", "get_user_manager"]

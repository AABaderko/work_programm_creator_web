"""Бизнес-логика пользователей."""

from __future__ import annotations

import uuid

from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.permissions import ADMIN_ROLE_CODE
from app.models.role import Role
from app.models.user import User
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserSelfUpdate, UserUpdate
from app.services.auth import UserManager


class UserService:
    def __init__(self, session: AsyncSession, user_manager: UserManager) -> None:
        self._session = session
        self._manager = user_manager
        self._users = UserRepository(session)
        self._roles = RoleRepository(session)

    async def list_users(
        self,
        *,
        search: str | None = None,
        role_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[User], int]:
        items = await self._users.list(search=search, role_id=role_id, skip=skip, limit=limit)
        total = await self._users.count(search=search, role_id=role_id)
        return items, total

    async def get_user(self, user_id: uuid.UUID) -> User:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("Пользователь не найден")
        return user

    async def create_user(self, payload: UserCreate) -> User:
        role = await self._get_role(payload.role_id)
        await self._ensure_unique(login=payload.login, email=payload.email)

        user = await self._manager.create(payload)
        await self._sync_superuser(user, role)
        return await self._reload(user)

    async def update_user(
        self,
        user_id: uuid.UUID,
        payload: UserUpdate,
        *,
        actor_id: uuid.UUID,
    ) -> User:
        user = await self.get_user(user_id)

        role: Role | None = None
        if payload.role_id is not None:
            role = await self._get_role(payload.role_id)
        if payload.login is not None:
            await self._ensure_unique(login=payload.login, exclude_id=user.id)
        if payload.email is not None:
            await self._ensure_unique(email=payload.email, exclude_id=user.id)
        if actor_id == user.id and payload.is_active is False:
            raise ConflictError("Нельзя деактивировать собственную учётную запись")

        updated = await self._manager.update(payload, user)
        if role is not None:
            await self._sync_superuser(updated, role)
        return await self._reload(updated)

    async def update_self(self, user: User, payload: UserSelfUpdate) -> User:
        if payload.email is not None:
            await self._ensure_unique(email=payload.email, exclude_id=user.id)
        updated = await self._manager.update(payload, user, safe=True)
        return await self._reload(updated)

    async def delete_user(self, user_id: uuid.UUID, *, actor_id: uuid.UUID) -> None:
        if user_id == actor_id:
            raise ConflictError("Нельзя удалить собственную учётную запись")

        user = await self.get_user(user_id)
        if user.is_superuser and await self._users.count_superusers() <= 1:
            raise ConflictError("Нельзя удалить последнего администратора")

        await self._manager.delete(user)

    async def _get_role(self, role_id: uuid.UUID) -> Role:
        role = await self._roles.get_by_id(role_id)
        if role is None:
            raise NotFoundError("Роль не найдена")
        return role

    async def _ensure_unique(
        self,
        *,
        login: str | None = None,
        email: EmailStr | None = None,
        exclude_id: uuid.UUID | None = None,
    ) -> None:
        if login is not None:
            existing = await self._users.get_by_login(login)
            if existing is not None and existing.id != exclude_id:
                raise ConflictError("Логин уже используется")
        if email is not None:
            existing = await self._users.get_by_email(str(email))
            if existing is not None and existing.id != exclude_id:
                raise ConflictError("Email уже используется")

    async def _sync_superuser(self, user: User, role: Role) -> None:
        """Администратором считается пользователь с ролью admin."""
        expected = role.code == ADMIN_ROLE_CODE
        if user.is_superuser != expected:
            user.is_superuser = expected
            await self._session.commit()

    async def _reload(self, user: User) -> User:
        await self._session.refresh(user, attribute_names=["role"])
        return user

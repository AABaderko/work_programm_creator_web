"""Бизнес-логика пользователей."""

from __future__ import annotations

import uuid

from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.directories import TEACHER_POSITION_CODE
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.permissions import ADMIN_ROLE_CODE
from app.models.cmk import Cmk
from app.models.position import Position
from app.models.role import Role
from app.models.user import User
from app.repositories.cmk import CmkRepository
from app.repositories.position import PositionRepository
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.schemas.user import (
    ChangePasswordRequest,
    UserCreate,
    UserSelfUpdate,
    UserUpdate,
)
from app.services.auth import UserManager


class UserService:
    def __init__(self, session: AsyncSession, user_manager: UserManager) -> None:
        self._session = session
        self._manager = user_manager
        self._users = UserRepository(session)
        self._roles = RoleRepository(session)
        self._positions = PositionRepository(session)
        self._cmks = CmkRepository(session)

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
        position = await self._get_position(payload.position_id)
        await self._ensure_cmk_exists(payload.cmk_id)
        self._ensure_teacher_in_cmk(position, payload.cmk_id)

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

        fields = payload.model_fields_set
        position_id = payload.position_id if "position_id" in fields else user.position_id
        cmk_id = payload.cmk_id if "cmk_id" in fields else user.cmk_id
        position = await self._get_position(position_id)
        await self._ensure_cmk_exists(cmk_id)
        self._ensure_teacher_in_cmk(position, cmk_id)

        updated = await self._manager.update(payload, user)
        if role is not None:
            await self._sync_superuser(updated, role)
        return await self._reload(updated)

    async def update_self(self, user: User, payload: UserSelfUpdate) -> User:
        if payload.email is not None:
            await self._ensure_unique(email=payload.email, exclude_id=user.id)
        updated = await self._manager.update(payload, user, safe=True)
        return await self._reload(updated)

    async def change_password(self, user: User, payload: ChangePasswordRequest) -> None:
        """Смена собственного пароля после проверки текущего пароля."""
        is_valid, updated_hash = self._manager.password_helper.verify_and_update(
            payload.current_password, user.hashed_password
        )
        if not is_valid:
            raise ValidationError("Текущий пароль указан неверно")

        # Хэш из verify_and_update устаревшего формата приоритетен, иначе хэшируем новый пароль.
        new_hash = self._manager.password_helper.hash(payload.new_password)
        user.hashed_password = updated_hash or new_hash
        await self._session.commit()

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

    async def _get_position(self, position_id: uuid.UUID | None) -> Position | None:
        if position_id is None:
            return None
        position = await self._positions.get_by_id(position_id)
        if position is None:
            raise NotFoundError("Должность не найдена")
        return position

    async def _ensure_cmk_exists(self, cmk_id: uuid.UUID | None) -> Cmk | None:
        if cmk_id is None:
            return None
        cmk = await self._cmks.get_by_id(cmk_id)
        if cmk is None:
            raise NotFoundError("ЦМК не найдена")
        return cmk

    @staticmethod
    def _ensure_teacher_in_cmk(position: Position | None, cmk_id: uuid.UUID | None) -> None:
        """Преподаватель обязан состоять в ЦМК; администрация — нет."""
        if position is not None and position.code == TEACHER_POSITION_CODE and cmk_id is None:
            raise ConflictError("Преподаватель должен состоять в ЦМК")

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
        # Повторный запрос подтягивает связанные сущности (роль, должность, ЦМК).
        refreshed = await self._users.get_by_id(user.id)
        if refreshed is None:
            raise NotFoundError("Пользователь не найден")
        return refreshed

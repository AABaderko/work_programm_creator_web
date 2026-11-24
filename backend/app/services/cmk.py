"""Бизнес-логика справочника ЦМК."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.cmk import Cmk
from app.repositories.cmk import CmkRepository
from app.repositories.department import DepartmentRepository
from app.repositories.user import UserRepository
from app.schemas.cmk import CmkCreate, CmkUpdate


class CmkService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._cmks = CmkRepository(session)
        self._departments = DepartmentRepository(session)
        self._users = UserRepository(session)

    async def list_cmks(self) -> list[Cmk]:
        return await self._cmks.list_all()

    async def get_cmk(self, cmk_id: uuid.UUID) -> Cmk:
        cmk = await self._cmks.get_by_id(cmk_id)
        if cmk is None:
            raise NotFoundError("ЦМК не найдена")
        return cmk

    async def create_cmk(self, payload: CmkCreate) -> Cmk:
        if await self._cmks.get_by_code(payload.code) is not None:
            raise ConflictError("ЦМК с таким кодом уже существует")
        if payload.chair_id is not None:
            await self._ensure_user_exists(payload.chair_id)
        if payload.department_id is not None:
            await self._ensure_department_exists(payload.department_id)
        cmk = Cmk(
            code=payload.code,
            name=payload.name,
            chair_id=payload.chair_id,
            department_id=payload.department_id,
            is_system=False,
        )
        self._session.add(cmk)
        await self._session.commit()
        return await self.get_cmk(cmk.id)

    async def update_cmk(self, cmk_id: uuid.UUID, payload: CmkUpdate) -> Cmk:
        cmk = await self.get_cmk(cmk_id)
        fields = payload.model_fields_set
        if payload.code is not None and payload.code != cmk.code:
            if await self._cmks.get_by_code(payload.code) is not None:
                raise ConflictError("ЦМК с таким кодом уже существует")
            cmk.code = payload.code
        if payload.name is not None:
            cmk.name = payload.name
        if "chair_id" in fields:
            chair_user = None
            if payload.chair_id is not None:
                chair_user = await self._users.get_by_id(payload.chair_id)
                if chair_user is None:
                    raise NotFoundError("Пользователь не найден")
            cmk.chair_id = payload.chair_id
            cmk.chair = chair_user
        if "department_id" in fields:
            department_obj = None
            if payload.department_id is not None:
                department_obj = await self._departments.get_by_id(payload.department_id)
                if department_obj is None:
                    raise NotFoundError("Отделение не найдено")
            cmk.department_id = payload.department_id
            cmk.department = department_obj
        await self._session.commit()
        return await self.get_cmk(cmk.id)

    async def delete_cmk(self, cmk_id: uuid.UUID) -> None:
        cmk = await self.get_cmk(cmk_id)
        if cmk.is_system:
            raise ConflictError("Системную ЦМК нельзя удалить")
        if await self._cmks.count_members(cmk_id) > 0:
            raise ConflictError("В ЦМК состоят пользователи, удаление невозможно")
        await self._session.delete(cmk)
        await self._session.commit()

    async def _ensure_user_exists(self, user_id: uuid.UUID) -> None:
        if await self._users.get_by_id(user_id) is None:
            raise NotFoundError("Пользователь не найден")

    async def _ensure_department_exists(self, department_id: uuid.UUID) -> None:
        if await self._departments.get_by_id(department_id) is None:
            raise NotFoundError("Отделение не найдено")

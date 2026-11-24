"""Бизнес-логика справочника отделений."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.department import Department
from app.repositories.department import DepartmentRepository
from app.repositories.user import UserRepository
from app.schemas.department import DepartmentCreate, DepartmentUpdate


class DepartmentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._departments = DepartmentRepository(session)
        self._users = UserRepository(session)

    async def list_departments(self) -> list[Department]:
        return await self._departments.list_all()

    async def get_department(self, department_id: uuid.UUID) -> Department:
        department = await self._departments.get_by_id(department_id)
        if department is None:
            raise NotFoundError("Отделение не найдено")
        return department

    async def create_department(self, payload: DepartmentCreate) -> Department:
        if await self._departments.get_by_code(payload.code) is not None:
            raise ConflictError("Отделение с таким кодом уже существует")
        if payload.head_id is not None:
            await self._ensure_user_exists(payload.head_id)
        department = Department(
            code=payload.code, name=payload.name, head_id=payload.head_id, is_system=False
        )
        self._session.add(department)
        await self._session.commit()
        return await self.get_department(department.id)

    async def update_department(
        self, department_id: uuid.UUID, payload: DepartmentUpdate
    ) -> Department:
        department = await self.get_department(department_id)
        fields = payload.model_fields_set
        if payload.code is not None and payload.code != department.code:
            if await self._departments.get_by_code(payload.code) is not None:
                raise ConflictError("Отделение с таким кодом уже существует")
            department.code = payload.code
        if payload.name is not None:
            department.name = payload.name
        if "head_id" in fields:
            head_user = None
            if payload.head_id is not None:
                head_user = await self._users.get_by_id(payload.head_id)
                if head_user is None:
                    raise NotFoundError("Пользователь не найден")
            department.head_id = payload.head_id
            department.head = head_user
        await self._session.commit()
        return await self.get_department(department.id)

    async def delete_department(self, department_id: uuid.UUID) -> None:
        department = await self.get_department(department_id)
        if department.is_system:
            raise ConflictError("Системное отделение нельзя удалить")
        if await self._departments.count_cmks(department_id) > 0:
            raise ConflictError("К отделению привязаны ЦМК, удаление невозможно")
        await self._session.delete(department)
        await self._session.commit()

    async def _ensure_user_exists(self, user_id: uuid.UUID) -> None:
        if await self._users.get_by_id(user_id) is None:
            raise NotFoundError("Пользователь не найден")

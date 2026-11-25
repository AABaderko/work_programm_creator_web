"""Справочник кодов специальностей и их отделений."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.specialty_department import SpecialtyDepartment
from app.repositories.department import DepartmentRepository
from app.repositories.specialty_department import SpecialtyDepartmentRepository
from app.schemas.specialty_department import SpecialtyDepartmentUpdate


class SpecialtyDepartmentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._specialties = SpecialtyDepartmentRepository(session)
        self._departments = DepartmentRepository(session)

    async def list_specialties(self) -> list[SpecialtyDepartment]:
        return await self._specialties.list_all()

    async def assign_department(
        self, specialty_id: uuid.UUID, payload: SpecialtyDepartmentUpdate
    ) -> SpecialtyDepartment:
        specialty = await self._specialties.get_by_id(specialty_id)
        if specialty is None:
            raise NotFoundError("Код специальности не найден")
        if "department_id" not in payload.model_fields_set:
            return specialty

        department = None
        if payload.department_id is not None:
            department = await self._departments.get_by_id(payload.department_id)
            if department is None:
                raise NotFoundError("Отделение не найдено")
        specialty.department_id = payload.department_id
        specialty.department = department
        await self._session.commit()
        updated = await self._specialties.get_by_id(specialty_id)
        if updated is None:  # практическая невозможность: строка только что обновлена
            raise NotFoundError("Код специальности не найден")
        return updated

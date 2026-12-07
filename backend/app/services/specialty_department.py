"""Справочник кодов специальностей и их отделений."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.specialty_text import clean_specialty_name
from app.models.specialty_department import SpecialtyDepartment
from app.repositories.department import DepartmentRepository
from app.repositories.specialty_department import SpecialtyDepartmentRepository
from app.schemas.specialty_department import SpecialtyDepartmentRead, SpecialtyDepartmentUpdate


class SpecialtyDepartmentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._specialties = SpecialtyDepartmentRepository(session)
        self._departments = DepartmentRepository(session)

    async def list_specialties(self) -> list[SpecialtyDepartmentRead]:
        rows = await self._specialties.list_all_with_names()
        return [self._to_read(specialty, spec_name) for specialty, spec_name in rows]

    @staticmethod
    def _to_read(specialty: SpecialtyDepartment, spec_name: str | None) -> SpecialtyDepartmentRead:
        return SpecialtyDepartmentRead(
            id=specialty.id,
            spec_code=specialty.spec_code,
            spec_name=clean_specialty_name(spec_name) if spec_name else None,
            department_id=specialty.department_id,
        )

    async def assign_department(
        self, specialty_id: uuid.UUID, payload: SpecialtyDepartmentUpdate
    ) -> SpecialtyDepartmentRead:
        specialty = await self._specialties.get_by_id(specialty_id)
        if specialty is None:
            raise NotFoundError("Код специальности не найден")
        if "department_id" not in payload.model_fields_set:
            return self._to_read(
                specialty, await self._specialties.get_plan_spec_name(specialty.spec_code)
            )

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
        return self._to_read(updated, await self._specialties.get_plan_spec_name(updated.spec_code))

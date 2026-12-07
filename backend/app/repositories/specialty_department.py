"""Доступ к справочнику кодов специальностей."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.educational_plan import EducationalPlan
from app.models.specialty_department import SpecialtyDepartment


class SpecialtyDepartmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, specialty_id: uuid.UUID) -> SpecialtyDepartment | None:
        result = await self._session.execute(
            select(SpecialtyDepartment).where(SpecialtyDepartment.id == specialty_id)
        )
        return result.scalar_one_or_none()

    async def get_by_code(self, spec_code: str) -> SpecialtyDepartment | None:
        result = await self._session.execute(
            select(SpecialtyDepartment).where(SpecialtyDepartment.spec_code == spec_code)
        )
        return result.scalar_one_or_none()

    async def ensure_code(self, spec_code: str) -> SpecialtyDepartment:
        """Добавить код, если его ещё нет, и вернуть существующую строку."""
        if (existing := await self.get_by_code(spec_code)) is not None:
            return existing
        specialty = SpecialtyDepartment(spec_code=spec_code)
        self._session.add(specialty)
        await self._session.flush()
        return specialty

    async def delete_by_code(self, spec_code: str) -> None:
        specialty = await self.get_by_code(spec_code)
        if specialty is not None:
            await self._session.delete(specialty)

    async def list_all_with_names(self) -> list[tuple[SpecialtyDepartment, str | None]]:
        """Коды с названием из первой подходящей записи учебного плана.

        Название не хранится в справочнике: оно берётся из плана при чтении.
        """
        first_name = (
            select(EducationalPlan.spec_name)
            .where(EducationalPlan.spec_code == SpecialtyDepartment.spec_code)
            .order_by(EducationalPlan.uploaded_at.asc(), EducationalPlan.id.asc())
            .limit(1)
            .correlate(SpecialtyDepartment)
            .scalar_subquery()
        )
        result = await self._session.execute(
            select(SpecialtyDepartment, first_name.label("spec_name")).order_by(
                SpecialtyDepartment.department_id.is_(None).desc(),
                SpecialtyDepartment.spec_code.asc(),
            )
        )
        return [(row[0], row[1]) for row in result.all()]

    async def get_plan_spec_name(self, spec_code: str) -> str | None:
        """Название из первой записи учебного плана с указанным кодом."""
        result = await self._session.execute(
            select(EducationalPlan.spec_name)
            .where(EducationalPlan.spec_code == spec_code)
            .order_by(EducationalPlan.uploaded_at.asc(), EducationalPlan.id.asc())
            .limit(1)
        )
        return result.scalar_one_or_none()

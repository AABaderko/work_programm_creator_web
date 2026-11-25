"""Доступ к справочнику кодов специальностей."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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

    async def list_all(self) -> list[SpecialtyDepartment]:
        # Сначала записи без отделения, затем по коду специальности.
        result = await self._session.execute(
            select(SpecialtyDepartment).order_by(
                SpecialtyDepartment.department_id.is_(None).desc(),
                SpecialtyDepartment.spec_code.asc(),
            )
        )
        return list(result.scalars().all())

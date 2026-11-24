from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cmk import Cmk
from app.models.department import Department


class DepartmentRepository:
    """Доступ к таблице отделений."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, department_id: uuid.UUID) -> Department | None:
        result = await self._session.execute(
            select(Department)
            .options(selectinload(Department.head))
            .where(Department.id == department_id)
        )
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> Department | None:
        result = await self._session.execute(select(Department).where(Department.code == code))
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Department]:
        result = await self._session.execute(
            select(Department)
            .options(selectinload(Department.head))
            .order_by(Department.name.asc())
        )
        return list(result.scalars().all())

    async def count_cmks(self, department_id: uuid.UUID) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(Cmk).where(Cmk.department_id == department_id)
        )
        return int(result.scalar_one())

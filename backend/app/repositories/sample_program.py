"""Доступ к примерным рабочим программам."""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.work_program import SampleProgram


class SampleProgramRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, sample_id: uuid.UUID) -> SampleProgram | None:
        result = await self._session.execute(
            select(SampleProgram)
            .where(SampleProgram.id == sample_id)
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def list_for_discipline(
        self,
        *,
        discipline_code: str | None,
        discipline_name: str,
        search: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[SampleProgram], int]:
        filters = [SampleProgram.discipline_name == discipline_name]
        if discipline_code:
            filters.append(
                or_(
                    SampleProgram.discipline_code == discipline_code,
                    SampleProgram.discipline_code.is_(None),
                )
            )
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    SampleProgram.discipline_name.ilike(pattern),
                    SampleProgram.discipline_code.ilike(pattern),
                )
            )
        statement = select(SampleProgram).where(*filters)
        total_result = await self._session.execute(
            select(func.count()).select_from(SampleProgram).where(*filters)
        )
        result = await self._session.execute(
            statement.order_by(SampleProgram.created_at.desc()).offset(skip).limit(limit)
        )
        return list(result.scalars().all()), int(total_result.scalar_one())

    async def add(self, sample: SampleProgram) -> None:
        self._session.add(sample)
        await self._session.flush()

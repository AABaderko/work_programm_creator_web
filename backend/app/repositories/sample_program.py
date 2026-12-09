"""Доступ к примерным рабочим программам."""

from __future__ import annotations

import uuid
from typing import Any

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
        discipline_code: str | None = None,
        discipline_name: str | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[SampleProgram], int]:
        # Без дисциплины возвращаются все примерные программы (страница списка).
        filters: list[Any] = []
        if discipline_name:
            filters.append(SampleProgram.discipline_name == discipline_name)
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

    async def list_all(self, *, search: str | None = None) -> list[SampleProgram]:
        """Все примерные программы, отсортированные по дате загрузки."""
        statement = select(SampleProgram)
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(
                    SampleProgram.discipline_name.ilike(pattern),
                    SampleProgram.discipline_code.ilike(pattern),
                )
            )
        result = await self._session.execute(
            statement.order_by(SampleProgram.created_at.desc())
        )
        return list(result.scalars().all())

    async def delete(self, sample: SampleProgram) -> None:
        await self._session.delete(sample)
        await self._session.flush()

    async def has_processing_for_user(self, user_id: uuid.UUID) -> bool:
        """Есть ли у пользователя файлы примерных программ в обработке ИИ."""
        statement = (
            select(SampleProgram.id)
            .where(SampleProgram.status == "processing", SampleProgram.created_by_id == user_id)
            .limit(1)
        )
        result = await self._session.execute(statement)
        return result.scalar_one_or_none() is not None

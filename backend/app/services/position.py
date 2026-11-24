"""Бизнес-логика справочника должностей."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.position import Position
from app.repositories.position import PositionRepository
from app.schemas.position import PositionCreate, PositionUpdate


class PositionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._positions = PositionRepository(session)

    async def list_positions(self) -> list[Position]:
        return await self._positions.list_all()

    async def get_position(self, position_id: uuid.UUID) -> Position:
        position = await self._positions.get_by_id(position_id)
        if position is None:
            raise NotFoundError("Должность не найдена")
        return position

    async def create_position(self, payload: PositionCreate) -> Position:
        if await self._positions.get_by_code(payload.code) is not None:
            raise ConflictError("Должность с таким кодом уже существует")
        position = Position(code=payload.code, name=payload.name, is_system=False)
        self._session.add(position)
        await self._session.commit()
        await self._session.refresh(position)
        return position

    async def update_position(self, position_id: uuid.UUID, payload: PositionUpdate) -> Position:
        position = await self.get_position(position_id)
        if payload.code is not None and payload.code != position.code:
            if position.is_system:
                raise ConflictError("Код системной должности нельзя изменить")
            if await self._positions.get_by_code(payload.code) is not None:
                raise ConflictError("Должность с таким кодом уже существует")
            position.code = payload.code
        if payload.name is not None:
            position.name = payload.name
        await self._session.commit()
        await self._session.refresh(position)
        return position

    async def delete_position(self, position_id: uuid.UUID) -> None:
        position = await self.get_position(position_id)
        if position.is_system:
            raise ConflictError("Системную должность нельзя удалить")
        if await self._positions.count_users(position_id) > 0:
            raise ConflictError("Должность назначена пользователям и не может быть удалена")
        await self._session.delete(position)
        await self._session.commit()

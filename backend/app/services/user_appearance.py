"""Личные настройки внешнего вида пользователя: палитра и режим темы."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.user_appearance import UserAppearance
from app.repositories.user_appearance import UserAppearanceRepository
from app.schemas.appearance import UserAppearanceUpdate


class UserAppearanceService:
    """Чтение и изменение личных настроек внешнего вида пользователя."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._appearances = UserAppearanceRepository(session)

    async def get_for_user(self, user: User) -> UserAppearance:
        """Настройки пользователя; при первом обращении создаются с значениями по умолчанию."""
        appearance = await self._appearances.get(user.id)
        if appearance is None:
            appearance = UserAppearance(user_id=user.id)
            await self._appearances.add(appearance)
            await self._session.commit()
            await self._session.refresh(appearance)
        return appearance

    async def update_for_user(self, user: User, payload: UserAppearanceUpdate) -> UserAppearance:
        appearance = await self.get_for_user(user)
        appearance.theme = payload.theme
        appearance.mode = payload.mode
        await self._session.commit()
        await self._session.refresh(appearance)
        return appearance

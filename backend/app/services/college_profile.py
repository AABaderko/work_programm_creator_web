"""Профиль образовательной организации."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.college_profile import CollegeProfile
from app.repositories.college_profile import CollegeProfileRepository
from app.schemas.college_profile import CollegeProfileUpdate


class CollegeProfileService:
    """Чтение и обновление единственной записи о колледже."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._profiles = CollegeProfileRepository(session)

    async def get_profile(self) -> CollegeProfile:
        profile = await self._profiles.get_singleton()
        if profile is None:
            profile = CollegeProfile()
            await self._profiles.add(profile)
            await self._session.commit()
            await self._session.refresh(profile)
        return profile

    async def update_profile(self, payload: CollegeProfileUpdate) -> CollegeProfile:
        profile = await self.get_profile()
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(profile, key, value)
        await self._session.commit()
        await self._session.refresh(profile)
        return profile

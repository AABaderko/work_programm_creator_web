"""Логика внешнего вида сайта: палитра и логотип."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.models.site_appearance import SiteAppearance
from app.models.stored_file import StoredFile
from app.repositories.site_appearance import SiteAppearanceRepository
from app.schemas.appearance import SiteAppearanceUpdate
from app.services.stored_file import StoredFileService


class SiteAppearanceService:
    """Чтение и изменение единственной записи настроек внешнего вида."""

    def __init__(self, session: AsyncSession, files: StoredFileService) -> None:
        self._session = session
        self._files = files
        self._appearances = SiteAppearanceRepository(session)

    async def get_appearance(self) -> SiteAppearance:
        appearance = await self._appearances.get_singleton()
        if appearance is None:
            appearance = SiteAppearance()
            await self._appearances.add(appearance)
            await self._session.commit()
            await self._session.refresh(appearance)
        return appearance

    async def update_theme(self, payload: SiteAppearanceUpdate) -> SiteAppearance:
        appearance = await self.get_appearance()
        appearance.theme = payload.theme
        appearance.site_name = payload.site_name
        appearance.logo_backdrop = payload.logo_backdrop
        await self._session.commit()
        await self._session.refresh(appearance)
        return appearance

    async def set_logo(
        self, content: bytes, file_name: str, content_type: str | None
    ) -> SiteAppearance:
        """Загрузить логотип; предыдущий файл удаляется."""
        if content_type is None or not content_type.startswith("image/"):
            raise ValidationError("Файл логотипа должен быть изображением")

        appearance = await self.get_appearance()
        previous_file_id = appearance.logo_file_id
        stored_file = await self._files.save(content, file_name, content_type)
        appearance.logo_file_id = stored_file.id
        await self._session.commit()
        if previous_file_id is not None:
            await self._files.delete(previous_file_id)
        await self._session.refresh(appearance)
        return appearance

    async def set_favicon(
        self, content: bytes, file_name: str, content_type: str | None
    ) -> SiteAppearance:
        """Загрузить favicon; предыдущий файл удаляется."""
        if content_type is None or not content_type.startswith("image/"):
            raise ValidationError("Файл favicon должен быть изображением")

        appearance = await self.get_appearance()
        previous_file_id = appearance.favicon_file_id
        stored_file = await self._files.save(content, file_name, content_type)
        appearance.favicon_file_id = stored_file.id
        await self._session.commit()
        if previous_file_id is not None:
            await self._files.delete(previous_file_id)
        await self._session.refresh(appearance)
        return appearance

    async def remove_logo(self) -> SiteAppearance:
        appearance = await self.get_appearance()
        previous_file_id = appearance.logo_file_id
        appearance.logo_file_id = None
        await self._session.commit()
        if previous_file_id is not None:
            await self._files.delete(previous_file_id)
        await self._session.refresh(appearance)
        return appearance

    async def remove_favicon(self) -> SiteAppearance:
        appearance = await self.get_appearance()
        previous_file_id = appearance.favicon_file_id
        appearance.favicon_file_id = None
        await self._session.commit()
        if previous_file_id is not None:
            await self._files.delete(previous_file_id)
        await self._session.refresh(appearance)
        return appearance

    async def get_logo(self) -> tuple[StoredFile, bytes]:
        """Содержимое логотипа для отдачи в браузер."""
        appearance = await self.get_appearance()
        if appearance.logo_file_id is None:
            raise NotFoundError("Логотип не загружен")
        return await self._files.read(appearance.logo_file_id)

    async def get_favicon(self) -> tuple[StoredFile, bytes]:
        """Содержимое favicon для отдачи в браузер."""
        appearance = await self.get_appearance()
        if appearance.favicon_file_id is None:
            raise NotFoundError("Favicon не загружен")
        return await self._files.read(appearance.favicon_file_id)

"""Справочник ролей и прав."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import PERMISSION_DESCRIPTIONS
from app.models.role import Role
from app.repositories.role import RoleRepository
from app.schemas.role import PermissionRead


class RoleService:
    def __init__(self, session: AsyncSession) -> None:
        self._roles = RoleRepository(session)

    async def list_roles(self) -> list[Role]:
        return await self._roles.list_all()

    def list_permissions(self) -> list[PermissionRead]:
        return [
            PermissionRead(code=code, description=description)
            for code, description in PERMISSION_DESCRIPTIONS.items()
        ]

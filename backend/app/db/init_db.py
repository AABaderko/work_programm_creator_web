"""Идемпотентное заполнение справочников и первого администратора."""

from __future__ import annotations

from fastapi_users.password import PasswordHelper
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.permissions import SYSTEM_ROLES
from app.models.role import Role
from app.models.user import User
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository


async def seed_roles(session: AsyncSession) -> dict[str, Role]:
    repository = RoleRepository(session)
    roles: dict[str, Role] = {}

    for definition in SYSTEM_ROLES:
        role = await repository.get_by_code(definition.code)
        if role is None:
            role = Role(
                code=definition.code,
                name=definition.name,
                description=definition.description,
                permissions=list(definition.permissions),
                is_system=True,
            )
            session.add(role)
        else:
            role.permissions = list(definition.permissions)
            role.name = definition.name
            role.description = definition.description
            role.is_system = True
        roles[definition.code] = role

    await session.commit()
    return roles


async def seed_admin(session: AsyncSession, settings: Settings) -> None:
    users = UserRepository(session)
    roles = await seed_roles(session)
    admin_role = roles["admin"]

    if await users.get_by_login(settings.admin_login) is not None:
        return
    if await users.get_by_email(settings.admin_email) is not None:
        return

    admin = User(
        login=settings.admin_login,
        email=settings.admin_email,
        hashed_password=PasswordHelper().hash(settings.admin_password),
        role_id=admin_role.id,
        is_active=True,
        is_superuser=True,
        is_verified=True,
    )
    session.add(admin)
    await session.commit()


async def init_db(session: AsyncSession, settings: Settings) -> None:
    """Вызывается при старте приложения."""
    await seed_admin(session, settings)

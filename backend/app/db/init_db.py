"""Идемпотентное заполнение справочников и первого администратора."""

from __future__ import annotations

from fastapi_users.password import PasswordHelper
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.directories import SYSTEM_CMKS, SYSTEM_DEPARTMENTS, SYSTEM_POSITIONS
from app.core.permissions import SYSTEM_ROLES
from app.models.cmk import Cmk
from app.models.department import Department
from app.models.position import Position
from app.models.role import Role
from app.models.user import User
from app.repositories.cmk import CmkRepository
from app.repositories.department import DepartmentRepository
from app.repositories.position import PositionRepository
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.services.document_template import seed_system_templates
from app.services.plan_section import seed_base_sections
from app.storage import FileStorage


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


async def seed_positions(session: AsyncSession) -> None:
    repository = PositionRepository(session)
    for definition in SYSTEM_POSITIONS:
        position = await repository.get_by_code(definition.code)
        if position is None:
            session.add(Position(code=definition.code, name=definition.name, is_system=True))
        else:
            position.name = definition.name
            position.is_system = True
    await session.commit()


async def seed_departments(session: AsyncSession) -> None:
    repository = DepartmentRepository(session)
    for definition in SYSTEM_DEPARTMENTS:
        department = await repository.get_by_code(definition.code)
        if department is None:
            session.add(Department(code=definition.code, name=definition.name, is_system=False))
        else:
            department.is_system = False
    await session.commit()


async def seed_cmks(session: AsyncSession) -> None:
    repository = CmkRepository(session)
    for definition in SYSTEM_CMKS:
        cmk = await repository.get_by_code(definition.code)
        if cmk is None:
            session.add(Cmk(code=definition.code, name=definition.name, is_system=False))
        else:
            cmk.is_system = False
    await session.commit()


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
        last_name="Администратор",
        first_name="Системный",
        hashed_password=PasswordHelper().hash(settings.admin_password),
        role_id=admin_role.id,
        is_active=True,
        is_superuser=True,
        is_verified=True,
    )
    session.add(admin)
    await session.commit()


async def init_db(
    session: AsyncSession,
    settings: Settings,
    storage: FileStorage | None = None,
) -> None:
    """Вызывается при старте приложения."""
    await seed_admin(session, settings)
    await seed_positions(session)
    await seed_departments(session)
    await seed_cmks(session)
    await seed_system_templates(session, settings, storage)
    await seed_base_sections(session)

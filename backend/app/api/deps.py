"""Общие зависимости API: авторизация, права, сервисы."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from fastapi_users import FastAPIUsers
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.permissions import Permission
from app.core.security import auth_backend
from app.db.session import get_async_session
from app.models.user import User
from app.repositories.user import UserRepository
from app.services.auth import UserManager, get_user_manager
from app.services.cmk import CmkService
from app.services.competency import CompetencyService
from app.services.department import DepartmentService
from app.services.discipline import (
    DisciplineCompetencyService,
    DisciplineControlService,
    DisciplineSemesterService,
    DisciplineService,
)
from app.services.educational_plan import EducationalPlanService
from app.services.plan_section import BaseSectionService, PlanSectionService
from app.services.position import PositionService
from app.services.practice import (
    PracticeCompetencyService,
    PracticeSemesterService,
    PracticeService,
)
from app.services.role import RoleService
from app.services.specialty_department import SpecialtyDepartmentService
from app.services.user import UserService

fastapi_users = FastAPIUsers[User, uuid.UUID](
    get_user_manager,
    [auth_backend],
)

_base_current_active_user = fastapi_users.current_user(active=True)


async def current_active_user(
    user: Annotated[User, Depends(_base_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> User:
    """Текущий активный пользователь с загруженными связями для сериализации."""
    loaded = await UserRepository(session).get_by_id(user.id)
    if loaded is None:
        raise NotFoundError("Пользователь не найден")
    return loaded


CurrentUser = Annotated[User, Depends(current_active_user)]


def require_permission(permission: Permission) -> Callable[[User], Awaitable[User]]:
    """Зависимость, проверяющая право текущего пользователя."""

    async def check_permission(user: CurrentUser) -> User:
        if user.is_superuser or permission.value in user.role.permissions:
            return user
        raise ForbiddenError(f"Требуется право: {permission.value}")

    return check_permission


async def get_user_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user_manager: Annotated[UserManager, Depends(get_user_manager)],
) -> UserService:
    return UserService(session=session, user_manager=user_manager)


async def get_role_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> RoleService:
    return RoleService(session)


async def get_position_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> PositionService:
    return PositionService(session)


async def get_cmk_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> CmkService:
    return CmkService(session)


async def get_department_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> DepartmentService:
    return DepartmentService(session)


async def get_educational_plan_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> EducationalPlanService:
    return EducationalPlanService(session)


async def get_specialty_department_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> SpecialtyDepartmentService:
    return SpecialtyDepartmentService(session)


async def get_base_section_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> BaseSectionService:
    return BaseSectionService(session)


async def get_plan_section_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> PlanSectionService:
    return PlanSectionService(session)


async def get_competency_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> CompetencyService:
    return CompetencyService(session)


async def get_discipline_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> DisciplineService:
    return DisciplineService(session)


async def get_discipline_semester_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> DisciplineSemesterService:
    return DisciplineSemesterService(session)


async def get_discipline_control_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> DisciplineControlService:
    return DisciplineControlService(session)


async def get_discipline_competency_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> DisciplineCompetencyService:
    return DisciplineCompetencyService(session)


async def get_practice_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> PracticeService:
    return PracticeService(session)


async def get_practice_semester_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> PracticeSemesterService:
    return PracticeSemesterService(session)


async def get_practice_competency_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> PracticeCompetencyService:
    return PracticeCompetencyService(session)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
RoleServiceDep = Annotated[RoleService, Depends(get_role_service)]
PositionServiceDep = Annotated[PositionService, Depends(get_position_service)]
CmkServiceDep = Annotated[CmkService, Depends(get_cmk_service)]
DepartmentServiceDep = Annotated[DepartmentService, Depends(get_department_service)]
SpecialtyDepartmentServiceDep = Annotated[
    SpecialtyDepartmentService, Depends(get_specialty_department_service)
]
EducationalPlanServiceDep = Annotated[EducationalPlanService, Depends(get_educational_plan_service)]
BaseSectionServiceDep = Annotated[BaseSectionService, Depends(get_base_section_service)]
PlanSectionServiceDep = Annotated[PlanSectionService, Depends(get_plan_section_service)]
CompetencyServiceDep = Annotated[CompetencyService, Depends(get_competency_service)]
DisciplineServiceDep = Annotated[DisciplineService, Depends(get_discipline_service)]
DisciplineSemesterServiceDep = Annotated[
    DisciplineSemesterService, Depends(get_discipline_semester_service)
]
DisciplineControlServiceDep = Annotated[
    DisciplineControlService, Depends(get_discipline_control_service)
]
DisciplineCompetencyServiceDep = Annotated[
    DisciplineCompetencyService, Depends(get_discipline_competency_service)
]
PracticeServiceDep = Annotated[PracticeService, Depends(get_practice_service)]
PracticeSemesterServiceDep = Annotated[
    PracticeSemesterService, Depends(get_practice_semester_service)
]
PracticeCompetencyServiceDep = Annotated[
    PracticeCompetencyService, Depends(get_practice_competency_service)
]

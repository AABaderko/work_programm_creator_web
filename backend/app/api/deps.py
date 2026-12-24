"""Общие зависимости API: авторизация, права, сервисы."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi_users import FastAPIUsers
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.document_templates import WORK_PROGRAM_BASE_CODE
from app.core.docx_renderer import DocxTemplateRenderer
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.permissions import Permission
from app.core.security import auth_backend
from app.db.session import get_async_session
from app.models.user import User
from app.repositories.user import UserRepository
from app.services.ai_settings import AiSettingsService
from app.services.auditorium import AuditoriumGroupService, AuditoriumService
from app.services.auth import UserManager, get_user_manager
from app.services.calendar_plan import CalendarPlanService
from app.services.cmk import CmkService
from app.services.college_profile import CollegeProfileService
from app.services.competency import CompetencyService
from app.services.department import DepartmentService
from app.services.discipline import (
    DisciplineCompetencyService,
    DisciplineControlService,
    DisciplineSemesterService,
    DisciplineService,
)
from app.services.document_template import DocumentTemplateService
from app.services.educational_plan import EducationalPlanService
from app.services.feedback import FeedbackService
from app.services.pdf_converter import LibreOfficePdfConverter, PdfConverter
from app.services.plan_section import BaseSectionService, PlanSectionService
from app.services.position import PositionService
from app.services.practice import (
    PracticeCompetencyService,
    PracticeSemesterService,
    PracticeService,
)
from app.services.publication import PublicationService
from app.services.role import RoleService
from app.services.site_appearance import SiteAppearanceService
from app.services.specialty_department import SpecialtyDepartmentService
from app.services.stored_file import StoredFileService
from app.services.user import UserService
from app.services.user_appearance import UserAppearanceService
from app.services.work_program import WorkProgramService
from app.services.work_program_settings import WorkProgramSettingsService
from app.storage import FileStorage, get_file_storage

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


async def get_college_profile_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> CollegeProfileService:
    return CollegeProfileService(session)


async def get_stored_file_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    storage: Annotated[FileStorage, Depends(get_file_storage)],
) -> StoredFileService:
    return StoredFileService(session, storage)


async def get_site_appearance_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    files: Annotated[StoredFileService, Depends(get_stored_file_service)],
) -> SiteAppearanceService:
    return SiteAppearanceService(session, files)


async def get_user_appearance_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> UserAppearanceService:
    return UserAppearanceService(session)


async def get_educational_plan_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    files: Annotated[StoredFileService, Depends(get_stored_file_service)],
) -> EducationalPlanService:
    return EducationalPlanService(session, files)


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


async def get_auditorium_group_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> AuditoriumGroupService:
    return AuditoriumGroupService(session)


async def get_auditorium_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> AuditoriumService:
    return AuditoriumService(session)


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


async def get_publication_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> PublicationService:
    return PublicationService(session)


async def get_feedback_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> FeedbackService:
    return FeedbackService(session)


@lru_cache(maxsize=1)
def get_docx_renderer() -> DocxTemplateRenderer:
    """Загрузить DOCX-шаблон рабочей программы один раз на процесс."""
    path = get_settings().work_program_template_path
    if not path.is_file():
        raise RuntimeError(f"DOCX-шаблон не найден: {path}")
    return DocxTemplateRenderer(path.read_bytes())


@lru_cache(maxsize=1)
def get_pdf_converter() -> PdfConverter:
    """Фабрика конвертеров: сейчас LibreOffice, позже — любой другой движок."""
    settings = get_settings()
    if settings.pdf_converter == "libreoffice":
        return LibreOfficePdfConverter(
            binary=settings.libreoffice_bin,
            timeout_seconds=settings.pdf_conversion_timeout_seconds,
            uno_python=settings.libreoffice_uno_python,
            concurrency=settings.pdf_conversion_concurrency,
        )
    raise RuntimeError(f"Неизвестный конвертер PDF: {settings.pdf_converter}")


async def get_document_template_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    files: Annotated[StoredFileService, Depends(get_stored_file_service)],
) -> DocumentTemplateService:
    return DocumentTemplateService(session, files)


async def get_work_program_renderer(
    templates: Annotated[DocumentTemplateService, Depends(get_document_template_service)],
    fallback: Annotated[DocxTemplateRenderer, Depends(get_docx_renderer)],
) -> DocxTemplateRenderer:
    """Рендерер по базовому шаблону из раздела «Шаблоны».

    Если файл базового шаблона не приложен в справочнике (например, шаблон
    ещё не инициализирован), используется шаблон с диска.
    """
    from_db = await templates.build_renderer(WORK_PROGRAM_BASE_CODE)
    return from_db if from_db is not None else fallback


async def get_work_program_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    files: Annotated[StoredFileService, Depends(get_stored_file_service)],
    renderer: Annotated[DocxTemplateRenderer, Depends(get_work_program_renderer)],
    converter: Annotated[PdfConverter, Depends(get_pdf_converter)],
) -> WorkProgramService:
    return WorkProgramService(session, files, renderer, converter)


async def get_work_program_settings_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> WorkProgramSettingsService:
    return WorkProgramSettingsService(session)


async def get_ai_settings_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> AiSettingsService:
    return AiSettingsService(session)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
RoleServiceDep = Annotated[RoleService, Depends(get_role_service)]
PositionServiceDep = Annotated[PositionService, Depends(get_position_service)]
CmkServiceDep = Annotated[CmkService, Depends(get_cmk_service)]
DepartmentServiceDep = Annotated[DepartmentService, Depends(get_department_service)]
CollegeProfileServiceDep = Annotated[CollegeProfileService, Depends(get_college_profile_service)]
SpecialtyDepartmentServiceDep = Annotated[
    SpecialtyDepartmentService, Depends(get_specialty_department_service)
]
EducationalPlanServiceDep = Annotated[EducationalPlanService, Depends(get_educational_plan_service)]
DocumentTemplateServiceDep = Annotated[
    DocumentTemplateService, Depends(get_document_template_service)
]
BaseSectionServiceDep = Annotated[BaseSectionService, Depends(get_base_section_service)]
PlanSectionServiceDep = Annotated[PlanSectionService, Depends(get_plan_section_service)]
CompetencyServiceDep = Annotated[CompetencyService, Depends(get_competency_service)]
AuditoriumGroupServiceDep = Annotated[AuditoriumGroupService, Depends(get_auditorium_group_service)]
AuditoriumServiceDep = Annotated[AuditoriumService, Depends(get_auditorium_service)]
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
PublicationServiceDep = Annotated[PublicationService, Depends(get_publication_service)]
FeedbackServiceDep = Annotated[FeedbackService, Depends(get_feedback_service)]
SiteAppearanceServiceDep = Annotated[SiteAppearanceService, Depends(get_site_appearance_service)]
UserAppearanceServiceDep = Annotated[UserAppearanceService, Depends(get_user_appearance_service)]
WorkProgramServiceDep = Annotated[WorkProgramService, Depends(get_work_program_service)]


async def get_calendar_plan_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    files: Annotated[StoredFileService, Depends(get_stored_file_service)],
    renderer: Annotated[DocxTemplateRenderer, Depends(get_docx_renderer)],
    converter: Annotated[PdfConverter, Depends(get_pdf_converter)],
) -> CalendarPlanService:
    return CalendarPlanService(session, files, renderer, converter)


CalendarPlanServiceDep = Annotated[CalendarPlanService, Depends(get_calendar_plan_service)]

WorkProgramSettingsServiceDep = Annotated[
    WorkProgramSettingsService, Depends(get_work_program_settings_service)
]
AiSettingsServiceDep = Annotated[AiSettingsService, Depends(get_ai_settings_service)]

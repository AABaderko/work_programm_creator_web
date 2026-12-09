"""Рабочие программы: черновик, этапы, примерные программы и файлы."""

from __future__ import annotations

import uuid
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Query,
    Response,
    UploadFile,
    status,
)

from app.api.deps import (
    CurrentUser,
    WorkProgramServiceDep,
    WorkProgramSettingsServiceDep,
    require_permission,
)
from app.core.permissions import Permission
from app.models.stored_file import StoredFile
from app.schemas.work_program import (
    AvailableDisciplineRead,
    PracticalSettingsRead,
    PracticalSettingsUpdate,
    SampleContentFullRead,
    SampleProgramList,
    SampleProgramRead,
    WorkProgramAdvance,
    WorkProgramCreate,
    WorkProgramDetail,
    WorkProgramList,
    WorkProgramRead,
    WorkProgramUpdate,
    WorkProgramValidationRead,
)
from app.services.sample_ai import process_sample
from app.storage import FileStorage, get_file_storage

DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

router = APIRouter(
    prefix="/work-programs",
    tags=["work-programs"],
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)


def _file_response(stored_file: StoredFile, content: bytes) -> Response:
    return Response(
        content=content,
        media_type=stored_file.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=utf-8''"
            + quote(stored_file.original_name)
        },
    )


@router.get(
    "",
    response_model=WorkProgramList,
    summary="Список рабочих программ",
)
async def list_work_programs(
    service: WorkProgramServiceDep,
    user: CurrentUser,
    only_own: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
) -> WorkProgramList:
    items, total = await service.list_read(user, only_own=only_own, skip=skip, limit=limit)
    return WorkProgramList(items=items, total=total)


@router.get(
    "/available-disciplines",
    response_model=list[AvailableDisciplineRead],
    summary="Дисциплины плана без созданной рабочей программы",
)
async def list_available_disciplines(
    plan_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> list[AvailableDisciplineRead]:
    return await service.available_disciplines(plan_id, user)


@router.get(
    "/settings/practical",
    response_model=PracticalSettingsRead,
    summary="Настройки практической подготовки",
)
async def get_practical_settings(
    service: WorkProgramSettingsServiceDep,
) -> PracticalSettingsRead:
    return await service.get()


@router.put(
    "/settings/practical",
    response_model=PracticalSettingsRead,
    summary="Изменить состав практической подготовки",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def update_practical_settings(
    payload: PracticalSettingsUpdate,
    service: WorkProgramSettingsServiceDep,
) -> PracticalSettingsRead:
    return await service.update(payload.practical_components)


@router.get(
    "/samples",
    response_model=SampleProgramList,
    summary="Все примерные программы или отфильтрованные по дисциплине",
)
async def list_samples(
    service: WorkProgramServiceDep,
    user: CurrentUser,
    discipline_code: str | None = Query(default=None, max_length=50),
    discipline_name: str | None = Query(default=None, min_length=1, max_length=500),
    search: str | None = Query(default=None, max_length=200),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> SampleProgramList:
    items, total = await service.list_samples(
        discipline_code=discipline_code,
        discipline_name=discipline_name,
        search=search,
        skip=skip,
        limit=limit,
    )
    return SampleProgramList(items=items, total=total)


@router.get(
    "/samples/contents/{content_id}",
    response_model=SampleContentFullRead,
    summary="Содержимое программы, извлечённое ИИ из файла",
)
async def get_sample_content(
    content_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> SampleContentFullRead:
    return await service.get_sample_content(content_id, user)


@router.delete(
    "/samples/{sample_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить примерную программу с файлами и извлечёнными данными",
)
async def delete_sample(
    sample_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> None:
    """Свою запись удаляет автор, чужую — только администратор или менеджер."""
    await service.delete_sample(sample_id, user)


@router.get(
    "/samples/{sample_id}/{kind}",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}, "application/octet-stream": {}}}},
    summary="Скачать файл примерной программы или его PDF-превью",
)
async def download_sample(
    sample_id: uuid.UUID,
    kind: Literal["file", "preview"],
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> Response:
    stored_file, content = await service.read_sample_file(sample_id, user, kind=kind)
    return _file_response(stored_file, content)


@router.post(
    "",
    response_model=WorkProgramDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Создать черновик рабочей программы",
)
async def create_work_program(
    payload: WorkProgramCreate,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> WorkProgramDetail:
    work_program = await service.create(payload, user)
    return await service.to_detail(work_program, user)


@router.get(
    "/{work_program_id}",
    response_model=WorkProgramDetail,
    summary="Получить рабочую программу со всеми этапами",
)
async def get_work_program(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> WorkProgramDetail:
    return await service.to_detail(await service.get(work_program_id, user), user)


@router.patch(
    "/{work_program_id}",
    response_model=WorkProgramDetail,
    summary="Сохранить данные этапа",
)
async def update_work_program(
    work_program_id: uuid.UUID,
    payload: WorkProgramUpdate,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> WorkProgramDetail:
    work_program = await service.update(work_program_id, payload, user)
    return await service.to_detail(work_program, user)


@router.delete(
    "/{work_program_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить рабочую программу",
)
async def delete_work_program(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> None:
    """Свою программу удаляет автор, чужую — только администратор или менеджер."""
    await service.delete(work_program_id, user)


@router.post(
    "/{work_program_id}/advance",
    response_model=WorkProgramDetail,
    summary="Перейти к следующему этапу после проверки",
)
async def advance_work_program(
    work_program_id: uuid.UUID,
    payload: WorkProgramAdvance,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> WorkProgramDetail:
    work_program = await service.advance(work_program_id, payload.step, user)
    return await service.to_detail(work_program, user)


@router.get(
    "/{work_program_id}/validation",
    response_model=WorkProgramValidationRead,
    summary="Проверить программу перед генерацией",
)
async def validate_work_program(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> WorkProgramValidationRead:
    detail = await service.to_detail(await service.get(work_program_id, user), user)
    return WorkProgramValidationRead(
        errors=detail.generation_errors,
        can_generate=not detail.generation_errors,
    )


@router.post(
    "/{work_program_id}/generate",
    response_model=WorkProgramRead,
    summary="Сформировать DOCX и PDF, если ошибок нет",
)
async def generate_work_program(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> WorkProgramRead:
    return service.to_read(await service.generate(work_program_id, user))


@router.get(
    "/{work_program_id}/samples",
    response_model=SampleProgramList,
    summary="Примерные программы, подходящие к дисциплине",
)
async def list_work_program_samples(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
    search: str | None = Query(default=None, max_length=200),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> SampleProgramList:
    items, total = await service.list_samples_for_work_program(
        work_program_id, user, search=search, skip=skip, limit=limit
    )
    return SampleProgramList(items=items, total=total)


@router.post(
    "/{work_program_id}/samples",
    response_model=SampleProgramRead,
    status_code=status.HTTP_201_CREATED,
    summary="Загрузить примерную программу и получить PDF-превью",
)
async def upload_work_program_sample(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
    background_tasks: BackgroundTasks,
    storage: Annotated[FileStorage, Depends(get_file_storage)],
    file: UploadFile = File(...),
) -> SampleProgramRead:
    sample = await service.upload_sample(
        work_program_id,
        user,
        file_name=file.filename or "sample.docx",
        content=await file.read(),
        content_type=file.content_type,
    )
    # Обработка ИИ продолжается после закрытия вкладки: фоновая задача
    # выполняется в процессе приложения со своей сессией базы данных.
    background_tasks.add_task(process_sample, sample.id, storage)
    return service.sample_read(sample)


@router.post(
    "/{work_program_id}/samples/contents/{content_id}/apply",
    response_model=WorkProgramDetail,
    summary="Перенести данные примерной программы в рабочую программу",
)
async def apply_sample_content(
    work_program_id: uuid.UUID,
    content_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> WorkProgramDetail:
    """Заменяет данные этапов данными примерной программы (с предупреждением в UI)."""
    work_program = await service.apply_sample_content(work_program_id, content_id, user)
    return await service.to_detail(work_program, user)


@router.get(
    "/{work_program_id}/docx",
    response_class=Response,
    responses={200: {"content": {DOCX_MEDIA_TYPE: {}}}},
    summary="Скачать рабочую программу в DOCX",
)
async def download_work_program_docx(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> Response:
    stored_file, content = await service.get_file(work_program_id, user, "docx")
    return _file_response(stored_file, content)


@router.get(
    "/{work_program_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
    summary="Скачать рабочую программу в PDF",
)
async def download_work_program_pdf(
    work_program_id: uuid.UUID,
    service: WorkProgramServiceDep,
    user: CurrentUser,
) -> Response:
    stored_file, content = await service.get_file(work_program_id, user, "pdf")
    return _file_response(stored_file, content)

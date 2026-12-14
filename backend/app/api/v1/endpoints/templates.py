"""Системный справочник шаблонов документов (рабочие программы, КТП).

Записи создаёт только backend: здесь нет эндпоинтов создания и удаления
шаблонов, пользователь может лишь скачивать файлы и загружать свои версии.
"""

from __future__ import annotations

import uuid
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile

from app.api.deps import DocumentTemplateServiceDep, require_permission
from app.core.permissions import Permission
from app.schemas.document_template import TemplateList, TemplateRead

router = APIRouter(
    prefix="/templates",
    tags=["templates"],
    dependencies=[Depends(require_permission(Permission.PLANS_READ))],
)


@router.get(
    "",
    response_model=TemplateList,
    summary="Список предопределённых шаблонов документов",
)
async def list_templates(
    service: DocumentTemplateServiceDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> TemplateList:
    items = await service.list_templates()
    page = items[skip : skip + limit]
    return TemplateList(items=page, total=len(items))


@router.get(
    "/{template_id}/file",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
    summary="Скачать файл шаблона",
)
async def download_template_file(
    template_id: uuid.UUID, service: DocumentTemplateServiceDep
) -> Response:
    stored_file, content = await service.get_file(template_id)
    return Response(
        content=content,
        media_type=stored_file.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=utf-8''"
            + quote(stored_file.original_name)
        },
    )


@router.post(
    "/{template_id}/file",
    response_model=TemplateRead,
    summary="Загрузить свою версию файла шаблона",
    dependencies=[Depends(require_permission(Permission.PLANS_MANAGE))],
)
async def upload_template_file(
    template_id: uuid.UUID,
    service: DocumentTemplateServiceDep,
    file: UploadFile = File(...),
) -> TemplateRead:
    content = await file.read()
    template = await service.upload_file(
        template_id, content, file.filename or "template.docx", file.content_type
    )
    return TemplateRead.model_validate(template)

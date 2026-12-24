"""Реестр системных шаблонов документов.

Новые виды и типы шаблонов добавляются только здесь (в backend): при старте
приложения записи создаются идемпотентно, пользователи интерфейса не могут
добавлять новые записи шаблонов.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.document_template import TemplateGroup

# Базовый шаблон, которым пользуются все рабочие программы при генерации.
WORK_PROGRAM_BASE_CODE = "work_program_base"
# Отдельный шаблон для профессиональных модулей: пока только место
# под загрузку и использование.
WORK_PROGRAM_PROFESSIONAL_MODULE_CODE = "work_program_professional_module"

# Базовый шаблон календарно-тематического плана (КТП).
KTP_BASE_CODE = "ktp_base"


@dataclass(frozen=True, slots=True)
class TemplateDefinition:
    """Описание системного шаблона документа."""

    code: str
    group: TemplateGroup
    name: str
    description: str
    # При первом запуске приложить файл по умолчанию из настроек backend.
    default_file: bool = False


SYSTEM_TEMPLATES: tuple[TemplateDefinition, ...] = (
    TemplateDefinition(
        code=WORK_PROGRAM_BASE_CODE,
        group=TemplateGroup.WORK_PROGRAMS,
        name="Базовый шаблон рабочей программы",
        description="Базовый шаблон, который используется всеми рабочими "
        "программами при генерации документа.",
        default_file=True,
    ),
    TemplateDefinition(
        code=WORK_PROGRAM_PROFESSIONAL_MODULE_CODE,
        group=TemplateGroup.WORK_PROGRAMS,
        name="Шаблон рабочей программы профессионального модуля",
        description="Отдельное место для загрузки и использования шаблона "
        "рабочей программы профессионального модуля.",
    ),
    TemplateDefinition(
        code=KTP_BASE_CODE,
        group=TemplateGroup.CALENDAR_PLANS,
        name="Базовый шаблон КТП",
        description=(
            "Базовый шаблон календарно-тематического плана. Используется при генерации КТП."
        ),
        default_file=True,
    ),
)

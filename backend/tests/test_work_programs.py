"""Тесты рабочей программы: черновик, этапы, валидация, файлы и доступ."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Any

import pytest
import pytest_asyncio
from app.api.deps import get_pdf_converter, get_work_program_renderer
from app.main import app
from app.services.pdf_converter import PreparedDocument
from app.services.work_program import _plan_kind_context
from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers
from tests.test_educational_plans import FILE_NAME, PLAN_XML, _import

DOCX_STUB = b"PK\x03\x04stub-docx"
PDF_STUB = b"%PDF-1.4 stub"
SAMPLE_BYTES = b"sample-program-content"
DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class _StubRenderer:
    """Рендерер-заглушка: запоминает контекст для проверок."""

    def __init__(self) -> None:
        self.last_context: Mapping[str, Any] | None = None

    def render(self, context: Mapping[str, Any]) -> bytes:
        self.last_context = context
        return DOCX_STUB


class _StubConverter:
    """Конвертер-заглушка вместо LibreOffice."""

    def __init__(self) -> None:
        self.last_file_name: str | None = None

    async def prepare(
        self, docx_content: bytes, *, file_name: str = "work-program.docx"
    ) -> PreparedDocument:
        self.last_file_name = file_name
        return PreparedDocument(docx=DOCX_STUB, pdf=PDF_STUB)


@pytest.fixture()
def renderer() -> _StubRenderer:
    return _StubRenderer()


@pytest.fixture()
def converter() -> _StubConverter:
    return _StubConverter()


@pytest_asyncio.fixture()
async def work_program_client(
    client: AsyncClient, renderer: _StubRenderer, converter: _StubConverter
) -> AsyncClient:
    app.dependency_overrides[get_work_program_renderer] = lambda: renderer
    app.dependency_overrides[get_pdf_converter] = lambda: converter
    return client


async def _plan_with_discipline(
    client: AsyncClient, token: str, *, xml: str = PLAN_XML, file_name: str = FILE_NAME
) -> tuple[dict[str, Any], dict[str, Any]]:
    response = await _import(client, token, xml=xml, file_name=file_name)
    assert response.status_code == 201, response.text
    plan: dict[str, Any] = response.json()
    disciplines = await client.get(
        f"{API_PREFIX}/disciplines",
        params={"plan_id": plan["id"]},
        headers=auth_headers(token),
    )
    assert disciplines.status_code == 200, disciplines.text
    items: list[dict[str, Any]] = disciplines.json()["items"]
    assert items
    return plan, items[0]


async def _create_draft(
    client: AsyncClient, token: str, plan: dict[str, Any], discipline: dict[str, Any]
) -> dict[str, Any]:
    created = await client.post(
        f"{API_PREFIX}/work-programs",
        json={"plan_id": plan["id"], "discipline_id": discipline["id"]},
        headers=auth_headers(token),
    )
    assert created.status_code == 201, created.text
    body: dict[str, Any] = created.json()
    return body


async def _patch(
    client: AsyncClient, token: str, work_program_id: str, payload: dict[str, Any]
) -> dict[str, Any]:
    response = await client.patch(
        f"{API_PREFIX}/work-programs/{work_program_id}",
        json=payload,
        headers=auth_headers(token),
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def _advance(
    client: AsyncClient, token: str, work_program_id: str, step: int
) -> dict[str, Any]:
    response = await client.post(
        f"{API_PREFIX}/work-programs/{work_program_id}/advance",
        json={"step": step},
        headers=auth_headers(token),
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def _competency_id(client: AsyncClient, token: str, plan_id: str) -> str:
    competencies = await client.get(
        f"{API_PREFIX}/competencies",
        params={"plan_id": plan_id},
        headers=auth_headers(token),
    )
    assert competencies.status_code == 200, competencies.text
    return str(competencies.json()["items"][0]["id"])


async def _create_auditorium(
    client: AsyncClient,
    token: str,
    plan_id: str,
    name: str = "Кабинет русского языка",
    group_name: str = "Кабинеты",
) -> str:
    groups = await client.get(
        f"{API_PREFIX}/auditorium-groups",
        params={"plan_id": plan_id},
        headers=auth_headers(token),
    )
    assert groups.status_code == 200, groups.text
    group = next(
        (item for item in groups.json()["items"] if item["name"] == group_name),
        None,
    )
    if group is None:
        created = await client.post(
            f"{API_PREFIX}/auditorium-groups",
            json={"plan_id": plan_id, "name": group_name},
            headers=auth_headers(token),
        )
        assert created.status_code == 201, created.text
        group = created.json()
    auditorium = await client.post(
        f"{API_PREFIX}/auditoriums",
        json={"plan_id": plan_id, "group_id": group["id"], "name": name},
        headers=auth_headers(token),
    )
    assert auditorium.status_code == 201, auditorium.text
    return str(auditorium.json()["id"])


async def _create_publication(
    client: AsyncClient,
    token: str,
    *,
    kind: str = "book",
    title: str,
    language: str = "ru",
    **fields: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"kind": kind, "title": title, "language": language, **fields}
    response = await client.post(
        f"{API_PREFIX}/publications",
        json=payload,
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


async def _fill_all_steps(
    client: AsyncClient, token: str, work_program: dict[str, Any]
) -> dict[str, Any]:
    work_program_id = work_program["id"]
    group_name = work_program["group_name"]
    await _patch(
        client,
        token,
        work_program_id,
        {"group_name": group_name},
    )
    await _advance(client, token, work_program_id, 1)
    await _advance(client, token, work_program_id, 2)
    await _advance(client, token, work_program_id, 3)

    competency_id = await _competency_id(client, token, work_program["plan_id"])
    detail = await _patch(
        client,
        token,
        work_program_id,
        {
            "competency_rows": [
                {"competency_id": competency_id, "kind": "skill", "text": "Работать с текстом"},
                {"competency_id": competency_id, "kind": "knowledge", "text": "Основы языка"},
            ],
            "hours": {
                "total_max": 84,
                "practical_components": ["practice", "lab"],
                "attestation_type": None,
                "rows": [
                    {"key": "practice", "label": "Практические занятия", "hours": 20},
                    {"key": "attestation", "label": "Промежуточная аттестация", "hours": 6},
                ],
            },
        },
    )
    assert detail["hours"]["practice_total"] == 20
    await _advance(client, token, work_program_id, 4)

    await _patch(
        client,
        token,
        work_program_id,
        {
            "sections": [
                {
                    "semester": 1,
                    "title": "Введение",
                    "themes": [
                        {
                            "title": "Введение в дисциплину",
                            "content": "Основные понятия",
                            "total_hours": 34,
                            "competency_codes": ["ОК 01"],
                            "entries": [],
                        }
                    ],
                },
                {
                    "semester": 2,
                    "title": "Практика",
                    "themes": [
                        {
                            "title": "Практическая часть",
                            "content": "Решение задач",
                            "total_hours": 0,
                            "entries": [
                                {"kind": "lecture", "title": "Теория практики", "hours": 30},
                                {"kind": "practice", "title": "Задачи", "hours": 8},
                                {"kind": "self_study", "title": "Подготовка реферата", "hours": 6},
                            ],
                        }
                    ],
                },
            ]
        },
    )
    await _advance(client, token, work_program_id, 5)

    auditorium_id = await _create_auditorium(client, token, work_program["plan_id"])
    await _patch(
        client,
        token,
        work_program_id,
        {"auditorium_ids": [auditorium_id]},
    )
    await _advance(client, token, work_program_id, 6)
    edition = await _create_publication(
        client,
        token,
        kind="book",
        title="Русский язык",
        title_info="учебник",
        authors="Иванов И. И.",
        place="Москва",
        publisher="Наука",
        year=2020,
        pages="400",
        isbn="978-5-02-000000-0",
    )
    await _patch(
        client,
        token,
        work_program_id,
        {"editions": [{"publication_id": edition["id"], "access_date": None}]},
    )
    await _advance(client, token, work_program_id, 7)
    final = await _patch(
        client,
        token,
        work_program_id,
        {
            "assessment_rows": [
                {"section": "skills", "column": "result", "text": "Умение работать с текстом"},
                {"section": "skills", "column": "criteria", "text": "Текст обработан верно"},
                {"section": "skills", "column": "method", "text": "Практическая работа"},
                {"section": "knowledge", "column": "result", "text": "Знание основ языка"},
                {"section": "knowledge", "column": "criteria", "text": "Ответ полный"},
                {"section": "knowledge", "column": "method", "text": "Устный опрос"},
            ]
        },
    )
    return final


async def test_create_draft_and_available_disciplines(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    available = await work_program_client.get(
        f"{API_PREFIX}/work-programs/available-disciplines",
        params={"plan_id": plan["id"]},
        headers=auth_headers(admin_token),
    )
    assert available.status_code == 200
    assert any(item["id"] == discipline["id"] for item in available.json())

    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    assert draft["current_step"] == 1
    assert draft["is_completed"] is False
    assert draft["verified"] is False
    assert draft["has_docx"] is False
    assert draft["has_pdf"] is False
    assert draft["hours"]["total_max"] == 84
    assert draft["hours"]["rows"]
    assert draft["validation_errors"]

    available_after = await work_program_client.get(
        f"{API_PREFIX}/work-programs/available-disciplines",
        params={"plan_id": plan["id"]},
        headers=auth_headers(admin_token),
    )
    assert available_after.status_code == 200
    assert all(item["id"] != discipline["id"] for item in available_after.json())

    duplicate = await work_program_client.post(
        f"{API_PREFIX}/work-programs",
        json={"plan_id": plan["id"], "discipline_id": discipline["id"]},
        headers=auth_headers(admin_token),
    )
    assert duplicate.status_code == 422
    assert "уже создана" in duplicate.json()["detail"]


async def test_responsible_persons_are_saved_as_text(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    responsible = draft["responsible"]
    assert [person["label"] for person in responsible] == [
        "Составитель",
        "Председатель ЦМК",
        "Протокол",
        "Приказ ФГОС",
        "Заведующий отделением",
        "Заместитель директора по УР",
        "Заведующий отделом по УМР",
    ]
    # Снимок создаётся из справочников, поэтому текст совпадает со ссылкой.
    assert all(person["full_name"] == person["linked_full_name"] for person in responsible)
    creator = next(person for person in responsible if person["label"] == "Составитель")
    # Составитель всегда показывает актуальное значение справочника
    # в формате рабочей программы «И.О. Фамилия».
    assert creator["full_name"] == "С. Администратор"
    assert creator["full_name"] == creator["linked_full_name"]
    assert creator["editable"] is False
    assert (
        next(person for person in responsible if person["label"] == "Председатель ЦМК")["editable"]
        is True
    )
    # Протокол и приказ не редактируются пользователем.
    protocol_initial = next(person for person in responsible if person["label"] == "Протокол")
    assert protocol_initial["editable"] is False
    assert protocol_initial["full_name"] == protocol_initial["linked_full_name"]
    order_initial = next(person for person in responsible if person["label"] == "Приказ ФГОС")
    assert order_initial["editable"] is False

    # Ручная правка сохраняется текстом, а создателя и документы подменить нельзя.
    updated = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {
            "responsible": [
                {"label": "Председатель ЦМК", "full_name": "Петров Пётр Петрович"},
                {"label": "Протокол", "full_name": "№ 7 от 15.06.2026"},
                {"label": "Составитель", "full_name": "Подмена создателя"},
            ]
        },
    )
    chair = next(
        person for person in updated["responsible"] if person["label"] == "Председатель ЦМК"
    )
    assert chair["full_name"] == "Петров Пётр Петрович"
    assert chair["linked_full_name"] is None
    protocol = next(person for person in updated["responsible"] if person["label"] == "Протокол")
    assert protocol["full_name"] == protocol_initial["full_name"]
    assert protocol["full_name"] == protocol["linked_full_name"]
    creator = next(person for person in updated["responsible"] if person["label"] == "Составитель")
    assert creator["full_name"] == "С. Администратор"

    # Текст хранится в программе и не подменяется при повторном чтении.
    reloaded = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        headers=auth_headers(admin_token),
    )
    assert reloaded.status_code == 200, reloaded.text
    assert (
        next(
            person
            for person in reloaded.json()["responsible"]
            if person["label"] == "Председатель ЦМК"
        )["full_name"]
        == "Петров Пётр Петрович"
    )

    # Очистка редактируемого поля сохраняется как null.
    cleared = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {"responsible": [{"label": "Председатель ЦМК", "full_name": ""}]},
    )
    assert (
        next(person for person in cleared["responsible"] if person["label"] == "Председатель ЦМК")[
            "full_name"
        ]
        is None
    )
    # Очистить протокол через API нельзя — он остаётся значением плана.
    cleared_protocol = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {"responsible": [{"label": "Протокол", "full_name": ""}]},
    )
    assert (
        next(person for person in cleared_protocol["responsible"] if person["label"] == "Протокол")[
            "full_name"
        ]
        == protocol_initial["linked_full_name"]
    )


async def test_practical_settings_control_hours_defaults(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    default = await work_program_client.get(
        f"{API_PREFIX}/work-programs/settings/practical", headers=auth_headers(admin_token)
    )
    assert default.status_code == 200
    assert default.json()["practical_components"] == [
        "practice",
        "lab",
        "course_project",
        "self_study",
    ]

    updated = await work_program_client.put(
        f"{API_PREFIX}/work-programs/settings/practical",
        json={"practical_components": ["practice", "lab"]},
        headers=auth_headers(admin_token),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["practical_components"] == ["practice", "lab"]

    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    assert draft["hours"]["practical_components"] == ["practice", "lab"]


async def test_practical_settings_validation(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    unknown = await work_program_client.put(
        f"{API_PREFIX}/work-programs/settings/practical",
        json={"practical_components": ["unknown"]},
        headers=auth_headers(admin_token),
    )
    assert unknown.status_code == 422

    empty = await work_program_client.put(
        f"{API_PREFIX}/work-programs/settings/practical",
        json={"practical_components": []},
        headers=auth_headers(admin_token),
    )
    assert empty.status_code == 422


async def test_step_gating_and_validation(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    work_program_id = draft["id"]

    skipped = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{work_program_id}/advance",
        json={"step": 2},
        headers=auth_headers(admin_token),
    )
    assert skipped.status_code == 422

    # Подтверждение проверки больше не требуется: достаточно заполнить группу.
    await _advance(work_program_client, admin_token, work_program_id, 1)
    await _advance(work_program_client, admin_token, work_program_id, 2)
    await _advance(work_program_client, admin_token, work_program_id, 3)
    await _advance(work_program_client, admin_token, work_program_id, 4)

    too_many = await _theme_overflow_advance(work_program_client, admin_token, work_program_id)
    assert too_many.status_code == 422
    assert "Семестр 1" in too_many.json()["detail"]


async def _theme_overflow_advance(client: AsyncClient, token: str, work_program_id: str) -> Any:
    await _patch(
        client,
        token,
        work_program_id,
        {
            "sections": [
                {
                    "semester": 1,
                    "title": "Слишком большой раздел",
                    "themes": [
                        {
                            "title": "Слишком большая тема",
                            "total_hours": 100,
                            "entries": [],
                        }
                    ],
                }
            ]
        },
    )
    return await client.post(
        f"{API_PREFIX}/work-programs/{work_program_id}/advance",
        json={"step": 5},
        headers=auth_headers(token),
    )


async def test_generate_uses_variative_part_field(
    work_program_client: AsyncClient,
    admin_token: str,
    renderer: _StubRenderer,
) -> None:
    """{{discipline.part}} подставляется со строчной буквы: «вариативная»/«обязательная»."""
    professional_block = (
        '    <block code="9" index="ОПЦ" name="Общепрофессиональный цикл">\n'
        '      <disc index="ОПЦ.01" name="Вариативная дисциплина" o_maxN="100" '
        'max_Var="100" Cmptns="1">\n'
        "        <semesters_info>\n"
        '          <semester num="1" itogo="50" lect="30" pr="20" />\n'
        '          <semester num="2" itogo="50" lect="30" pr="20" />\n'
        "        </semesters_info>\n"
        "      </disc>\n"
        "    </block>\n"
    )
    xml = PLAN_XML.replace("<Plan>\n", "<Plan>\n" + professional_block)
    plan, discipline = await _plan_with_discipline(
        work_program_client, admin_token, xml=xml, file_name="000группа 958_название.osf"
    )
    assert discipline["index"] == "ОПЦ.01"
    assert discipline["is_variative"] is True
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    final = await _fill_all_steps(work_program_client, admin_token, draft)
    assert final["current_step"] == 8

    generated = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{final['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert generated.status_code == 200, generated.text

    assert renderer.last_context is not None
    discipline_context = renderer.last_context["discipline"]
    assert isinstance(discipline_context, Mapping)
    assert discipline_context["part"] == "вариативная"
    assert discipline_context["part_instrumental"] == "вариативной"
    assert discipline_context["is_variative"] is True


async def test_invalid_competency_text_is_rejected(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    competency_id = await _competency_id(work_program_client, admin_token, plan["id"])

    response = await work_program_client.patch(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        json={
            "competency_rows": [
                {
                    "competency_id": competency_id,
                    "kind": "skill",
                    "text": "«Начинается с символа»",
                }
            ]
        },
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422


async def test_generate_after_all_steps(
    work_program_client: AsyncClient,
    admin_token: str,
    renderer: _StubRenderer,
    converter: _StubConverter,
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    # Подписи, отредактированные на этапе 1, попадают в документ сохранённым текстом.
    # Протокол и приказ при этом не меняются: они берутся из учебного плана.
    await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {
            "responsible": [
                {
                    "label": "Заместитель директора по УР",
                    "full_name": "Сидоров Сидор Сидорович",
                },
                {"label": "Протокол", "full_name": "№ 7 от 15.06.2026"},
                {"label": "Приказ ФГОС", "full_name": "№ 99 от 20.08.2025"},
            ]
        },
    )
    final = await _fill_all_steps(work_program_client, admin_token, draft)
    assert final["current_step"] == 8
    assert final["validation_errors"] == []

    generated = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{final['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert generated.status_code == 200, generated.text
    body = generated.json()
    assert body["is_completed"] is True
    assert body["has_docx"] is True
    assert body["has_pdf"] is True
    assert body["docx_file_name"] == "РП 956 Русский язык.docx"
    assert converter.last_file_name == "РП 956 Русский язык.docx"

    assert renderer.last_context is not None
    plan_context = renderer.last_context["plan"]
    assert isinstance(plan_context, Mapping)
    assert plan_context["spec_code"] == "09.02.06"
    assert plan_context["is_spo"] is True
    assert plan_context["is_specialty"] is True
    # Обязательная дисциплина: в шаблон подставляется «обязательная» со строчной буквы.
    discipline_context = renderer.last_context["discipline"]
    assert isinstance(discipline_context, Mapping)
    assert discipline_context["part"] == "обязательная"
    assert discipline_context["part_instrumental"] == "обязательной"
    assert discipline_context["is_variative"] is False
    # Протокол и приказ берутся из учебного плана, ручная правка игнорируется.
    assert plan_context["ratif_number"] == plan["ratif_number"]
    assert str(plan_context["ratif_date"]).startswith("2026-05-25")
    assert plan_context["fgos_number"] == plan["fgos_number"]
    assert str(plan_context["fgos_date"]).startswith("2023-07-10")
    context_positions = renderer.last_context["positions"]
    assert isinstance(context_positions, Mapping)
    deputy = context_positions["deputy_ur"]
    assert isinstance(deputy, Mapping)
    assert deputy["full_name"] == "Сидоров Сидор Сидорович"
    # ФИО всех пользователей в документе — в формате «И.О. Фамилия».
    user_context = renderer.last_context["user"]
    assert isinstance(user_context, Mapping)
    assert user_context["full_name"] == "С. Администратор"
    context_competencies = renderer.last_context["competencies"]
    assert isinstance(context_competencies, list)
    assert context_competencies[0]["skills"][0]["text"] == "Работать с текстом"
    context_themes = renderer.last_context["themes"]
    assert isinstance(context_themes, list)
    names = [row["name"] for row in context_themes]
    assert "Раздел 1. Введение" in names
    assert "Тема 1.1 Введение в дисциплину" in names
    assert "Раздел 2. Практика" in names
    assert "Тема 2.1 Практическая часть" in names
    assert "Всего" in names
    theme_row = next(
        row for row in context_themes if row["name"] == "Тема 1.1 Введение в дисциплину"
    )
    assert theme_row["competencies"] == "ОК 01"
    assert theme_row["content"] == "Содержание"
    assert theme_row["vmerge"] == "restart"
    # Лекционные занятия идут без приписки, практические — с припиской.
    lecture_row = next(row for row in context_themes if row["content"] == "Теория практики")
    assert lecture_row["total_hours"] == 30
    practical_row = next(
        row for row in context_themes if row["content"] == "Практическая работа №1. Задачи"
    )
    assert practical_row["total_hours"] == 8
    separator_row = next(
        row
        for row in context_themes
        if row["content"] == "В том числе практических занятий и лабораторных работ"
    )
    assert separator_row["total_hours"] == 8
    # Самостоятельные занятия идут без приписки — только название.
    self_study_row = next(row for row in context_themes if row["content"] == "Подготовка реферата")
    assert self_study_row["total_hours"] == 6
    self_study_separator = next(
        row for row in context_themes if row["content"] == "Самостоятельные работы"
    )
    assert self_study_separator["total_hours"] == 6
    section_row = next(row for row in context_themes if row["name"] == "Раздел 1. Введение")
    assert section_row["merge_columns"] == 2
    assert section_row["bold_cells"] == [0, 1]
    attestation_row = next(
        row for row in context_themes if row["name"] == "Промежуточная аттестация (Экзамен)"
    )
    assert attestation_row["merge_columns"] == 2
    # Аттестация разбита по типам из учебного плана: экзамен и зачет.
    attestation_names = [
        row["name"] for row in context_themes if row["name"].startswith("Промежуточная аттестация")
    ]
    assert attestation_names == [
        "Промежуточная аттестация (Экзамен)",
        "Промежуточная аттестация (Зачет)",
    ]
    assert all(
        row["merge_columns"] == 2
        for row in context_themes
        if row["name"].startswith("Промежуточная аттестация")
    )
    total_row = next(row for row in context_themes if row["name"] == "Всего")
    assert total_row["total_hours"] == 84
    assert total_row["merge_columns"] == 2
    context_hours = renderer.last_context["hours"]
    assert isinstance(context_hours, Mapping)
    assert context_hours["practice_total"] == 20
    context_material = renderer.last_context["material_support"]
    assert context_material == ['Кабинеты: "Кабинет русского языка"']
    context_editions = renderer.last_context["editions"]
    assert context_editions == [
        "1. Иванов И. И. Русский язык : учебник. — Москва : Наука, 2020. — 400 с. "
        "— ISBN 978-5-02-000000-0. — Текст : непосредственный"
    ]

    # Электронный источник получает дату обращения внутри программы.
    portal = await _create_publication(
        work_program_client,
        admin_token,
        kind="electronic",
        title="Портал колледжа",
        publisher="Колледж связи",
        year=2026,
        url="https://portal.example.com/library",
    )
    await _patch(
        work_program_client,
        admin_token,
        body["id"],
        {
            "editions": [
                {"publication_id": final["editions"][0]["publication_id"], "access_date": None},
                {
                    "publication_id": portal["id"],
                    "access_date": "2026-12-08",
                },
            ]
        },
    )
    generated = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{body['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert generated.status_code == 200, generated.text
    assert renderer.last_context is not None
    assert renderer.last_context["editions"] == [
        "1. Иванов И. И. Русский язык : учебник. — Москва : Наука, 2020. — 400 с. "
        "— ISBN 978-5-02-000000-0. — Текст : непосредственный",
        "2. Портал колледжа. — Колледж связи, 2026. — Текст : электронный. — "
        "URL: https://portal.example.com/library (дата обращения: 08.12.2026)",
    ]

    docx = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{body['id']}/docx", headers=auth_headers(admin_token)
    )
    assert docx.status_code == 200
    assert docx.content == DOCX_STUB
    assert docx.headers["content-type"].startswith(DOCX_CONTENT_TYPE)

    pdf = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{body['id']}/pdf", headers=auth_headers(admin_token)
    )
    assert pdf.status_code == 200
    assert pdf.content == PDF_STUB


async def test_edition_validation_and_delete_protection(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Неизвестный источник отклоняется, используемый нельзя удалить."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    unknown = uuid.uuid4()
    response = await work_program_client.patch(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        json={"editions": [{"publication_id": str(unknown), "access_date": None}]},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Выбранный источник отсутствует в справочнике изданий"

    edition = await _create_publication(work_program_client, admin_token, title="Пособие")
    await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {"editions": [{"publication_id": edition["id"], "access_date": None}]},
    )
    deleted = await work_program_client.delete(
        f"{API_PREFIX}/publications/{edition['id']}",
        headers=auth_headers(admin_token),
    )
    assert deleted.status_code == 409, deleted.text
    assert (
        deleted.json()["detail"]
        == "Источник используется в рабочих программах и не может быть удалён"
    )


async def test_electronic_edition_requires_access_date(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Дату обращения электронного источника задаёт сама рабочая программа."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    await _fill_all_steps(work_program_client, admin_token, draft)

    portal = await _create_publication(
        work_program_client,
        admin_token,
        kind="electronic",
        title="Портал колледжа",
        url="https://portal.example.com",
    )
    without_date = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {"editions": [{"publication_id": portal["id"], "access_date": None}]},
    )
    messages = [error["message"] for error in without_date["validation_errors"]]
    assert "Укажите дату обращения для источника «Портал колледжа»" in messages

    with_date = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {"editions": [{"publication_id": portal["id"], "access_date": "2026-12-08"}]},
    )
    assert with_date["validation_errors"] == []


async def test_additional_editions_render_in_separate_chapter(
    work_program_client: AsyncClient,
    admin_token: str,
    renderer: _StubRenderer,
) -> None:
    """Дополнительные источники хранятся отдельной категорией и идут своей главой.

    Основной список обязателен, дополнительный — нет: без дополнительных
    источников главы в документе не будет (пустой список в контексте рендера).
    """
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    await _fill_all_steps(work_program_client, admin_token, draft)

    book = await _create_publication(
        work_program_client, admin_token, title="Основной учебник", year=2021
    )
    extra = await _create_publication(
        work_program_client, admin_token, title="Дополнение", year=2022
    )
    detailed = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {
            "editions": [
                {"publication_id": book["id"], "access_date": None, "category": "main"},
                {
                    "publication_id": extra["id"],
                    "access_date": None,
                    "category": "additional",
                },
            ]
        },
    )
    editions = detailed["editions"]
    assert [edition["category"] for edition in editions] == ["main", "additional"]
    assert detailed["validation_errors"] == []

    # Только дополнительные источники не проходят валидацию: основной список обязателен.
    only_additional = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {
            "editions": [
                {"publication_id": extra["id"], "access_date": None, "category": "additional"}
            ]
        },
    )
    messages = [error["message"] for error in only_additional["validation_errors"]]
    assert "Выберите хотя бы одно издание из справочника" in messages

    # Основной список без дополнительных — глава «Дополнительные источники» пустая.
    only_main = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {"editions": [{"publication_id": book["id"], "access_date": None, "category": "main"}]},
    )
    generated = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{only_main['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert generated.status_code == 200, generated.text
    assert renderer.last_context is not None
    context_editions = renderer.last_context["editions"]
    assert len(context_editions) == 1
    assert "Основной учебник" in context_editions[0]
    assert renderer.last_context["additional_editions"] == []
    assert renderer.last_context["has_additional_editions"] is False

    # С дополнительными источниками они нумеруются отдельно, с 1.
    with_additional = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {
            "editions": [
                {"publication_id": book["id"], "access_date": None, "category": "main"},
                {
                    "publication_id": extra["id"],
                    "access_date": None,
                    "category": "additional",
                },
            ]
        },
    )
    generated = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{with_additional['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert generated.status_code == 200, generated.text
    assert renderer.last_context is not None
    context_editions = renderer.last_context["editions"]
    context_additional = renderer.last_context["additional_editions"]
    assert len(context_editions) == 1
    assert context_editions[0].startswith("1. ")
    assert len(context_additional) == 1
    assert context_additional[0].startswith("1. ")
    assert "Дополнение" in context_additional[0]
    assert renderer.last_context["has_additional_editions"] is True


async def test_material_support_groups_selected_auditoriums(
    work_program_client: AsyncClient,
    admin_token: str,
    renderer: _StubRenderer,
) -> None:
    """В DOCX каждая группа аудиторий — отдельный абзац, аудитории — в одной строке."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    final = await _fill_all_steps(work_program_client, admin_token, draft)

    sport = await _create_auditorium(
        work_program_client,
        admin_token,
        plan["id"],
        name="Спортивный зал",
        group_name="Залы",
    )
    hall = await _create_auditorium(
        work_program_client,
        admin_token,
        plan["id"],
        name="Актовый зал",
        group_name="Залы",
    )
    await _patch(
        work_program_client,
        admin_token,
        final["id"],
        {"auditorium_ids": [*final["auditorium_ids"], sport, hall]},
    )

    generated = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{final['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert generated.status_code == 200, generated.text
    assert renderer.last_context is not None
    assert renderer.last_context["material_support"] == [
        'Кабинеты: "Кабинет русского языка"',
        'Залы: "Спортивный зал", "Актовый зал"',
    ]


async def test_auditorium_from_other_plan_is_rejected(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    other_plan, _ = await _plan_with_discipline(
        work_program_client, admin_token, file_name="000группа 957_название.osf"
    )
    foreign = await _create_auditorium(
        work_program_client, admin_token, other_plan["id"], name="Чужая аудитория"
    )

    response = await work_program_client.patch(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        json={"auditorium_ids": [foreign]},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Аудитория не принадлежит выбранному учебному плану"


async def test_generate_is_blocked_until_all_steps(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    response = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422
    assert "этапы" in response.json()["detail"]


async def test_sample_upload_and_preview(
    work_program_client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def no_process(sample_id: uuid.UUID, storage: Any) -> None:
        return None

    monkeypatch.setattr("app.api.v1.endpoints.work_programs.process_sample", no_process)
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    uploaded = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples",
        files={
            "file": (
                "sample.docx",
                SAMPLE_BYTES,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=auth_headers(admin_token),
    )
    assert uploaded.status_code == 201, uploaded.text
    sample = uploaded.json()
    # Дисциплина записи определяется ИИ из файла, а не из рабочей программы.
    assert sample["discipline_name"] == ""
    assert sample["has_preview_pdf"] is True

    samples = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples",
        headers=auth_headers(admin_token),
    )
    assert samples.status_code == 200
    assert samples.json()["total"] == 1
    assert samples.json()["items"][0]["id"] == sample["id"]

    preview = await work_program_client.get(
        f"{API_PREFIX}/work-programs/samples/{sample['id']}/preview",
        headers=auth_headers(admin_token),
    )
    assert preview.status_code == 200
    assert preview.content == PDF_STUB

    detail = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(admin_token)
    )
    assert detail.status_code == 200
    # Запись создаётся сразу, но пользователь привязывает её сам после обработки ИИ.
    assert detail.json()["sample_program"] is None
    assert detail.json()["samples_processing"] is True


async def test_list_only_own_and_access(work_program_client: AsyncClient, admin_token: str) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    roles = await work_program_client.get(f"{API_PREFIX}/roles", headers=auth_headers(admin_token))
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created_user = await work_program_client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "worker",
            "email": "worker@example.com",
            "last_name": "Петров",
            "first_name": "Пётр",
            "patronymic": "Петрович",
            "password": "secure-pass-123",
            "role_id": user_role["id"],
        },
        headers=auth_headers(admin_token),
    )
    assert created_user.status_code == 201, created_user.text
    login = await work_program_client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "worker", "password": "secure-pass-123"},
    )
    assert login.status_code == 200, login.text
    worker_token = login.json()["access_token"]

    own = await work_program_client.get(
        f"{API_PREFIX}/work-programs", headers=auth_headers(worker_token)
    )
    assert own.status_code == 200
    assert own.json()["total"] == 0

    all_programs = await work_program_client.get(
        f"{API_PREFIX}/work-programs", headers=auth_headers(admin_token)
    )
    assert all_programs.status_code == 200
    assert all_programs.json()["total"] == 1

    only_own = await work_program_client.get(
        f"{API_PREFIX}/work-programs",
        params={"only_own": "true"},
        headers=auth_headers(admin_token),
    )
    assert only_own.status_code == 200
    assert only_own.json()["total"] == 1

    forbidden = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(worker_token)
    )
    assert forbidden.status_code == 403


async def test_delete_work_program(work_program_client: AsyncClient, admin_token: str) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    deleted = await work_program_client.delete(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(admin_token)
    )
    assert deleted.status_code == 204

    missing = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(admin_token)
    )
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Рабочая программа не найдена"

    listing = await work_program_client.get(
        f"{API_PREFIX}/work-programs", headers=auth_headers(admin_token)
    )
    assert listing.status_code == 200
    assert listing.json()["total"] == 0


async def test_cannot_delete_someone_elses_work_program(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    roles = await work_program_client.get(f"{API_PREFIX}/roles", headers=auth_headers(admin_token))
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created_user = await work_program_client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "deleter",
            "email": "deleter@example.com",
            "last_name": "Сидоров",
            "first_name": "Сидор",
            "patronymic": "Сидорович",
            "password": "secure-pass-123",
            "role_id": user_role["id"],
        },
        headers=auth_headers(admin_token),
    )
    assert created_user.status_code == 201, created_user.text
    login = await work_program_client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "deleter", "password": "secure-pass-123"},
    )
    assert login.status_code == 200, login.text
    worker_token = login.json()["access_token"]

    denied = await work_program_client.delete(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(worker_token)
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Удалять можно только свою рабочую программу"

    survived = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(admin_token)
    )
    assert survived.status_code == 200


async def test_manager_can_view_and_edit_others_program(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Менеджер видит и редактирует программы других пользователей.

    Обычный пользователь — нет: просмотр и редактирование чужой программы
    ему запрещены.
    """
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    roles = await work_program_client.get(f"{API_PREFIX}/roles", headers=auth_headers(admin_token))
    manager_role = next(role for role in roles.json() if role["code"] == "manager")
    user_role = next(role for role in roles.json() if role["code"] == "user")

    tokens: dict[str, str] = {}
    for login, role_id in (("wp-manager", manager_role["id"]), ("wp-viewer", user_role["id"])):
        created = await work_program_client.post(
            f"{API_PREFIX}/users",
            json={
                "login": login,
                "email": f"{login}@example.com",
                "last_name": login,
                "first_name": login,
                "password": "secure-pass-123",
                "role_id": role_id,
            },
            headers=auth_headers(admin_token),
        )
        assert created.status_code == 201, created.text
        logged = await work_program_client.post(
            f"{API_PREFIX}/auth/jwt/login",
            data={"username": login, "password": "secure-pass-123"},
        )
        assert logged.status_code == 200, logged.text
        tokens[login] = logged.json()["access_token"]

    manager_headers = auth_headers(tokens["wp-manager"])
    viewer_headers = auth_headers(tokens["wp-viewer"])

    # Менеджер видит чужую программу в списке и может её открыть.
    listed = await work_program_client.get(f"{API_PREFIX}/work-programs", headers=manager_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    viewed = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=manager_headers
    )
    assert viewed.status_code == 200

    # Менеджер может редактировать чужую программу.
    renamed = {"group_name": f"Группа {draft['id'][:4]}", "verified": False}
    updated = await work_program_client.patch(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        json=renamed,
        headers=manager_headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["group_name"] == renamed["group_name"]

    # Обычный пользователь: и просмотр, и редактирование чужой программы запрещены.
    denied_view = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=viewer_headers
    )
    assert denied_view.status_code == 403
    assert denied_view.json()["detail"] == "Нет доступа к этой рабочей программе"

    denied_edit = await work_program_client.patch(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        json={"group_name": "Попытка"},
        headers=viewer_headers,
    )
    assert denied_edit.status_code == 403
    assert denied_edit.json()["detail"] == "Редактировать можно только свою рабочую программу"


async def test_work_programs_require_auth(work_program_client: AsyncClient) -> None:
    assert (await work_program_client.get(f"{API_PREFIX}/work-programs")).status_code == 401
    payload = {"plan_id": str(uuid.uuid4()), "discipline_id": str(uuid.uuid4())}
    assert (
        await work_program_client.post(f"{API_PREFIX}/work-programs", json=payload)
    ).status_code == 401


def test_plan_kind_context_separates_level_and_program_kind() -> None:
    context = _plan_kind_context("спо", "профессия")
    assert context["is_spo"] is True
    assert context["is_npo"] is False
    assert context["is_profession"] is True
    assert context["is_specialty"] is False
    assert context["program_type_nominative"] == "профессия"
    assert context["program_type_genitive"] == "профессии"
    assert context["education_level"] == "СПО"
    assert context["profession_genitive"] == "профессии"
    assert context["specialty_nominative"] == "специальность"


def test_plan_kind_context_for_specialty() -> None:
    context = _plan_kind_context("спо", "специальность")
    assert context["is_spo"] is True
    assert context["is_npo"] is False
    assert context["is_profession"] is False
    assert context["is_specialty"] is True
    assert context["program_type_nominative"] == "специальность"
    assert context["program_type_genitive"] == "специальности"


async def test_missing_file_returns_404(work_program_client: AsyncClient, admin_token: str) -> None:
    missing_id = uuid.uuid4()
    for kind in ("docx", "pdf"):
        response = await work_program_client.get(
            f"{API_PREFIX}/work-programs/{missing_id}/{kind}",
            headers=auth_headers(admin_token),
        )
        assert response.status_code == 404
        assert response.json()["detail"] == "Рабочая программа не найдена"


async def test_advance_step5_without_themes(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Этап 5 можно пройти без тем: они не обязательны для перехода дальше."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    work_program_id = draft["id"]

    await _patch(
        work_program_client,
        admin_token,
        work_program_id,
        {"verified": True, "group_name": draft["group_name"]},
    )
    await _advance(work_program_client, admin_token, work_program_id, 1)
    await _advance(work_program_client, admin_token, work_program_id, 2)
    await _advance(work_program_client, admin_token, work_program_id, 3)
    await _advance(work_program_client, admin_token, work_program_id, 4)

    final = await _advance(work_program_client, admin_token, work_program_id, 5)
    assert final["current_step"] == 6


async def test_hours_rows_include_all_kinds_with_zero(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """В часах отображаются все виды работ, включая нулевые; обязательные часы скрыты."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    rows = draft["hours"]["rows"]
    keys = [row["key"] for row in rows]
    assert "mandatory" not in keys
    assert set(keys) == {
        "self_study",
        "theory",
        "practice",
        "lab",
        "course_project",
        "consultations",
        "attestation",
    }
    assert any(row["hours"] == 0 for row in rows)
    assert keys[-1] == "attestation"
    # Тип аттестации не задан учебным планом — поле можно редактировать.
    assert draft["hours"]["attestation_type"] is None
    assert draft["hours"]["attestation_type_locked"] is False


async def test_attestation_type_locked_by_plan(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Тип аттестации из учебного плана нельзя менять в рабочей программе."""
    xml = PLAN_XML.replace('<control ID="2" complete="1" />', '<control ID="5" complete="1" />')
    plan, discipline = await _plan_with_discipline(
        work_program_client, admin_token, xml=xml, file_name="группа 957_курсовая работа.osf"
    )
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    assert draft["hours"]["attestation_type"] == "работа"
    assert draft["hours"]["attestation_type_locked"] is True


DIFF_XML = """<?xml version="1.0" encoding="utf-8"?>
<Document type="РУП СПО" OST="4" FGOS4="True" LastWrite="16.06.2026 16:52:13">
  <Title spec_shifr="09.02.77" spec_name="Дифф дисциплина" RYP_number="521"
         GOS_date="10.07.2023 0:00:00" year_begin="2026" ed_form="Очная">
    <Ratif RatifDocNum="4" RatifDate="25.05.2026" WhoRatif="ЦМК" />
  </Title>
  <Plan>
    <block code="2" index="ОП" name="ОБЩЕОБРАЗОВАТЕЛЬНАЯ ПОДГОТОВКА">
      <disc index="ОП.01" name="Дифф дисциплина" o_maxN="50" itogo_oN="50" itogo_teory="30"
            Cmptns="1">
        <semesters_info>
          <semester num="1" itogo="50" lect="30" pr="20">
            <control ID="3" complete="1" />
          </semester>
        </semesters_info>
      </disc>
    </block>
  </Plan>
  <Competences>
    <item code="1" index="ОК 1" name="Выбирать способы решения задач" />
  </Competences>
</Document>
"""


async def test_attestation_split_by_control_type(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Промежуточная аттестация разбивается по типам из учебного плана."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)

    # Часы аттестации в плане указаны только по семестрам (6 + 6), без итога.
    assert draft["hours"]["mandatory_diff_credits"] is True
    assert draft["hours"]["attestation_rows"] == [
        {
            "key": "attestation_1",
            "label": "Промежуточная аттестация (Экзамен)",
            "hours": 0,
            "moved_from": [],
        },
        {
            "key": "attestation_2",
            "label": "Промежуточная аттестация (Зачет)",
            "hours": 0,
            "moved_from": [],
        },
    ]

    # После сохранения часов аттестации они распределяются по типам семестров.
    detail = await _patch(
        work_program_client,
        admin_token,
        draft["id"],
        {
            "hours": {
                "total_max": 84,
                "practical_components": ["practice"],
                "attestation_type": None,
                "rows": [
                    {"key": "attestation", "label": "Промежуточная аттестация", "hours": 12},
                ],
            }
        },
    )
    assert detail["hours"]["attestation_rows"] == [
        {
            "key": "attestation_1",
            "label": "Промежуточная аттестация (Экзамен)",
            "hours": 6,
            "moved_from": [],
        },
        {
            "key": "attestation_2",
            "label": "Промежуточная аттестация (Зачет)",
            "hours": 6,
            "moved_from": [],
        },
    ]


async def test_diff_credit_takes_last_lecture_hours(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Переключатель «Обязательные дифференцированные зачеты»: последняя лекция в счет диф зачета.

    Часы промежуточной аттестации в плане не указаны, в семестре стоит
    дифференцированный зачет: два часа последней лекции переходят из теории
    в аттестацию. Выключение переключателя возвращает часы в лекции.
    """
    plan, discipline = await _plan_with_discipline(
        work_program_client,
        admin_token,
        xml=DIFF_XML,
        file_name="группа 958_дифф зачет.osf",
    )
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    hours = draft["hours"]

    # Часы аттестации в плане не указаны — работает переключатель (включен по умолчанию).
    assert hours["mandatory_diff_credits"] is True
    assert hours["attestation_rows"] == [
        {
            "key": "attestation_3",
            "label": "Промежуточная аттестация (Дифференцированный зачет)",
            "hours": 2,
            "moved_from": ["лекций"],
        }
    ]
    by_key = {row["key"]: row["hours"] for row in hours["rows"]}
    assert by_key["attestation"] == 2
    assert by_key["theory"] == 28
    # В семестре часы тоже уменьшаются (этап 5 считает лимит из них).
    sem = {row["number"]: row for row in draft["discipline_semesters"]}[1]
    assert sem["theory_hours"] == 28
    assert sem["total_hours"] == 48

    # Выключаем переключатель на учебном плане — часы возвращаются в лекции.
    updated = await work_program_client.patch(
        f"{API_PREFIX}/educational-plans/{plan['id']}",
        json={"mandatory_diff_credits": False},
        headers=auth_headers(admin_token),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["mandatory_diff_credits"] is False

    detail = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(admin_token)
    )
    assert detail.status_code == 200, detail.text
    hours = detail.json()["hours"]
    assert hours["mandatory_diff_credits"] is False
    assert hours["attestation_rows"] == [
        {
            "key": "attestation_3",
            "label": "Промежуточная аттестация (Дифференцированный зачет)",
            "hours": 0,
            "moved_from": [],
        }
    ]
    by_key = {row["key"]: row["hours"] for row in hours["rows"]}
    assert by_key["attestation"] == 0
    assert by_key["theory"] == 30
    sem = {row["number"]: row for row in detail.json()["discipline_semesters"]}[1]
    assert sem["theory_hours"] == 30
    assert sem["total_hours"] == 50


DIFF_NO_LECTURE_XML = DIFF_XML.replace(
    '<semester num="1" itogo="50" lect="30" pr="20">',
    '<semester num="1" itogo="50" pr="30" lab="10">',
).replace(
    'itogo_teory="30"',
    'itogo_pract="30" itogo_lab="10"',
)


async def test_diff_credit_falls_back_to_practice_hours(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Если лекционных часов нет, часы диф зачета берутся из практических."""
    plan, discipline = await _plan_with_discipline(
        work_program_client,
        admin_token,
        xml=DIFF_NO_LECTURE_XML,
        file_name="группа 959_дифф зачет без лекций.osf",
    )
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    hours = draft["hours"]

    assert hours["attestation_rows"] == [
        {
            "key": "attestation_3",
            "label": "Промежуточная аттестация (Дифференцированный зачет)",
            "hours": 2,
            "moved_from": ["практических занятий"],
        }
    ]
    by_key = {row["key"]: row["hours"] for row in hours["rows"]}
    assert by_key["attestation"] == 2
    # Часов лекций нет — перенос из практических занятий.
    assert by_key["practice"] == 28
    assert by_key["lab"] == 10


async def test_sections_numbering_and_entry_hours(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Разделы нумеруются подряд, темы — раздел.тема, работы — общими номерами."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    work_program_id = draft["id"]
    await _patch(
        work_program_client,
        admin_token,
        work_program_id,
        {"verified": True, "group_name": draft["group_name"]},
    )
    await _advance(work_program_client, admin_token, work_program_id, 1)
    await _advance(work_program_client, admin_token, work_program_id, 2)
    await _advance(work_program_client, admin_token, work_program_id, 3)
    await _advance(work_program_client, admin_token, work_program_id, 4)

    payload = {
        "sections": [
            {
                "semester": 1,
                "title": "Первый",
                "themes": [
                    {
                        "title": "Тема А",
                        "total_hours": 10,
                        "competency_codes": ["ОК 01", "ОК 02"],
                        "entries": [
                            {"kind": "practice", "hours": 4},
                            {"kind": "lab", "hours": 2},
                            {"kind": "self_study", "hours": 3},
                        ],
                    },
                    {
                        "title": "Тема Б",
                        "total_hours": 5,
                        "entries": [{"kind": "practice", "hours": 6}],
                    },
                ],
            },
            {
                "semester": 2,
                "title": "Второй",
                "themes": [
                    {
                        "title": "Тема В",
                        "total_hours": 4,
                        "entries": [
                            {"kind": "practice", "hours": 2},
                            {"kind": "lab", "hours": 3},
                        ],
                    }
                ],
            },
        ]
    }
    detail = await _patch(work_program_client, admin_token, work_program_id, payload)
    sections = detail["sections"]
    assert [section["number"] for section in sections] == [1, 2]
    assert sections[0]["themes"][0]["number"] == "1.1"
    assert sections[0]["themes"][1]["number"] == "1.2"
    assert sections[1]["themes"][0]["number"] == "2.1"

    labels = [
        entry["label"]
        for section in sections
        for theme in section["themes"]
        for entry in theme["entries"]
    ]
    assert labels == [
        "Практическая работа 1",
        "Лабораторная работа 1",
        "Самостоятельная работа",
        "Практическая работа 2",
        "Практическая работа 3",
        "Лабораторная работа 2",
    ]

    first = sections[0]
    assert first["total_hours"] == 30
    assert first["practical_hours"] == 12
    assert first["self_study_hours"] == 3
    assert first["has_practical_lab"] is True
    assert first["themes"][0]["competency_codes"] == ["ОК 01", "ОК 02"]
    assert first["themes"][1]["competency_codes"] == []

    # Перестановка тем меняет их нумерацию: 1.1 становится бывшая вторая тема.
    payload["sections"][0]["themes"] = list(reversed(payload["sections"][0]["themes"]))
    reordered = await _patch(work_program_client, admin_token, work_program_id, payload)
    assert reordered["sections"][0]["themes"][0]["title"] == "Тема Б"
    assert reordered["sections"][0]["themes"][0]["number"] == "1.1"
    assert reordered["sections"][0]["themes"][1]["number"] == "1.2"


async def test_generation_requires_matching_thematic_hours(
    work_program_client: AsyncClient, admin_token: str
) -> None:
    """Несовпадение часов тем с объёмом дисциплины блокирует генерацию."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    work_program_id = draft["id"]
    await _patch(
        work_program_client,
        admin_token,
        work_program_id,
        {"verified": True, "group_name": draft["group_name"]},
    )
    await _advance(work_program_client, admin_token, work_program_id, 1)
    await _advance(work_program_client, admin_token, work_program_id, 2)
    await _advance(work_program_client, admin_token, work_program_id, 3)
    await _advance(work_program_client, admin_token, work_program_id, 4)

    detail = await _patch(
        work_program_client,
        admin_token,
        work_program_id,
        {
            "sections": [
                {
                    "semester": 1,
                    "title": "Раздел",
                    "themes": [{"title": "Тема", "total_hours": 20, "entries": []}],
                }
            ]
        },
    )
    messages = [error["message"] for error in detail["generation_errors"]]
    assert any("не хватает" in message for message in messages)
    assert not any("не хватает" in error["message"] for error in detail["validation_errors"])

    advanced = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{work_program_id}/advance",
        json={"step": 5},
        headers=auth_headers(admin_token),
    )
    assert advanced.status_code == 200, advanced.text


async def test_generated_files_are_cleared_after_update(
    work_program_client: AsyncClient,
    admin_token: str,
    renderer: _StubRenderer,
    converter: _StubConverter,
) -> None:
    """После правки созданной программы файлы DOCX/PDF удаляются сразу."""
    plan, discipline = await _plan_with_discipline(work_program_client, admin_token)
    draft = await _create_draft(work_program_client, admin_token, plan, discipline)
    final = await _fill_all_steps(work_program_client, admin_token, draft)

    generated = await work_program_client.post(
        f"{API_PREFIX}/work-programs/{final['id']}/generate",
        headers=auth_headers(admin_token),
    )
    assert generated.status_code == 200, generated.text
    assert generated.json()["has_docx"] is True
    assert generated.json()["has_pdf"] is True

    update = await work_program_client.patch(
        f"{API_PREFIX}/work-programs/{final['id']}",
        json={"auditorium_ids": final["auditorium_ids"]},
        headers=auth_headers(admin_token),
    )
    assert update.status_code == 200, update.text
    body = update.json()
    assert body["has_docx"] is False
    assert body["has_pdf"] is False
    assert body["is_completed"] is False

    response = await work_program_client.get(
        f"{API_PREFIX}/work-programs/{final['id']}/pdf",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422

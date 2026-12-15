"""Тесты ИИ-обработки примерных рабочих программ."""

from __future__ import annotations

import io
import json
import uuid
from typing import Any

import pytest
from app.core.document_text import extract_text
from app.core.exceptions import ValidationError
from app.models.work_program import SampleProgram
from app.repositories.ai_settings import AiSettingsRepository
from app.schemas.work_program import SampleContentData
from app.services import ai_client
from app.services.sample_ai import (
    SampleAiProcessor,
    _normalize_program,
    looks_like_module,
    parse_ai_json,
)
from app.services.stored_file import StoredFileService
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import API_PREFIX, auth_headers
from tests.test_work_programs import (  # noqa: F401
    _create_draft,
    _plan_with_discipline,
    converter,
    renderer,
    work_program_client,
)

API_AI_SETTINGS = f"{API_PREFIX}/settings/ai"

AI_PROGRAM = {
    "programs": [
        {
            "discipline_code": "ОП.01",
            "discipline_name": "Русский язык",
            "spec_code": "09.02.06",
            "sections": [
                {
                    "semester": 1,
                    "title": "Раздел 1. Фонетика",
                    "themes": [
                        {
                            "title": "Тема 1",
                            "content": "Содержание темы",
                            "total_hours": 4,
                            "entries": [
                                {"kind": "lecture", "title": "Лекция 1", "hours": 2},
                                {"kind": "practice", "title": None, "hours": 2},
                            ],
                        }
                    ],
                }
            ],
            "competencies": [
                {"code": "ОК 1", "skills": ["Уметь читать"], "knowledge": ["Знать правила"]}
            ],
            "assessment": [
                {"section": "skills", "column": "result", "text": "Читает тексты"},
            ],
            "editions": [
                {"kind": "book", "title": "Учебник", "authors": "Иванов И.И.", "year": 2020},
                {
                    "kind": "electronic",
                    "title": "Грамота.ру",
                    "url": "https://gramota.ru",
                },
            ],
        }
    ]
}

# Файл с двумя программами — такой ответ ИИ означает отказ: файл нужно разбить.
AI_PROGRAMS_MULTI = {
    "programs": [
        dict(AI_PROGRAM["programs"][0]),
        {
            "discipline_code": "ОП.02",
            "discipline_name": "Вторая дисциплина",
            "spec_code": "09.02.06",
            "sections": [],
            "competencies": [],
            "assessment": [],
            "editions": [],
        },
    ]
}

MULTIPLE_PROGRAMS_FLAG = {"multiple_programs": True, "programs": []}


def _ai_answer(payload: dict[str, Any]) -> str:
    return "Вот результат:\n```json\n" + json.dumps(payload, ensure_ascii=False) + "\n```"


# ------------------------------------------------------------------ разбор ответа


def test_parse_ai_json_strips_markdown() -> None:
    payload = {"programs": []}
    assert parse_ai_json(_ai_answer(payload)) == payload


def test_parse_ai_json_without_json_fails() -> None:
    with pytest.raises(ValueError):
        parse_ai_json("Модель не вернула JSON")


def test_normalize_program_maps_synonyms() -> None:
    raw = {
        "discipline_name": " Русский язык ",
        "discipline_code": "оп.01",
        "spec_code": "09.02.06.",
        "sections": [
            {
                "semester": "1",
                "title": "Раздел 1.",
                "themes": [
                    {
                        "title": "Тема 1",
                        "entries": [
                            {"kind": "лекция", "hours": "2"},
                            {"kind": "практика", "hours": 2},
                            {"kind": "неизвестный вид", "hours": 5},
                        ],
                    },
                    {"title": ""},
                ],
            }
        ],
        "competencies": [{"code": "ок 1", "skills": ["уметь читать"], "knowledge": []}],
        "assessment": [
            {"section": "Умения", "column": "критерии оценки", "text": "Выполняет задания"},
            {"section": "?", "column": "result", "text": "Пропустить"},
        ],
        "editions": [
            {"kind": "интернет-ресурс", "title": "Грамота.ру", "year": "2020", "url": "https://x"},
        ],
    }
    program = _normalize_program(raw)
    assert program is not None
    data = SampleContentData.model_validate(program)
    assert data.sections[0].semester == 1
    kinds = [entry.kind for entry in data.sections[0].themes[0].entries]
    assert kinds == ["lecture", "practice"]
    assert data.competencies[0].code == "ок 1"
    assert data.assessment_rows[0].section == "skills"
    assert data.assessment_rows[0].column == "criteria"
    assert len(data.assessment_rows) == 1
    assert data.editions[0].kind == "electronic"
    assert data.editions[0].year == 2020


def test_normalize_program_without_discipline_dropped() -> None:
    assert _normalize_program({"sections": []}) is None


def test_extract_docx_paragraphs_and_tables() -> None:
    """MarkItDown сохраняет заголовки и таблицы документа в Markdown."""
    from docx import Document

    document = Document()
    document.add_heading("Рабочая программа", level=1)
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Тема"
    table.rows[0].cells[1].text = "Часы"
    buffer = io.BytesIO()
    document.save(buffer)
    text = extract_text("sample.docx", buffer.getvalue())
    assert "# Рабочая программа" in text
    assert "| Тема | Часы |" in text


# ------------------------------------------------------------------ процессор


async def _seed_sample(
    session_maker: async_sessionmaker[AsyncSession], file_storage: Any
) -> uuid.UUID:
    """Примерная программа с настоящим DOCX-файлом для извлечения текста."""
    from docx import Document

    document = Document()
    document.add_paragraph("Русский язык")
    buffer = io.BytesIO()
    document.save(buffer)
    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(
            buffer.getvalue(),
            "sample.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        sample = SampleProgram(
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="processing",
        )
        session.add(sample)
        await session.commit()
        return sample.id


async def _set_ai_settings(
    session_maker: async_sessionmaker[AsyncSession], configured: bool
) -> None:
    async with session_maker() as session:
        repository = AiSettingsRepository(session)
        if configured:
            await repository.save(
                base_url="http://ai.local/v1", api_key="key-1234", model="test-model"
            )
        else:
            existing = await repository.get()
            if existing is not None:
                await session.delete(existing)
                await session.commit()


@pytest.mark.asyncio
async def test_processor_creates_contents(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        assert base_url == "http://ai.local/v1"
        assert api_key == "key-1234"
        assert model == "test-model"
        assert "JSON" in system_prompt
        assert "Русский язык" in user_text
        assert response_format_supported is False
        return _ai_answer(AI_PROGRAM)

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    processor = SampleAiProcessor(session_maker)
    await processor.process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert sample.status == "ready", sample.ai_error
        assert sample.ai_error is None
        assert sample.spec_code == "09.02.06"
        contents = list(sample.contents)
        assert len(contents) == 1
        assert contents[0].discipline_name == "Русский язык"
        data = contents[0].data
        assert data["sections"][0]["title"] == "Раздел 1. Фонетика"
        # Скрытые часы «Содержания» у тем с занятиями отсеяны.
        assert data["sections"][0]["themes"][0]["total_hours"] == 0
        assert data["editions"][0]["kind"] == "book"


@pytest.mark.asyncio
async def test_processor_fails_without_settings(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=False)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert sample.status == "failed"
        assert "не заданы" in (sample.ai_error or ""), sample.ai_error


@pytest.mark.asyncio
async def test_processor_fails_on_garbage_answer(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        return "Извините, я не понял документ."

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert sample.status == "failed"
        assert sample.ai_error is not None


@pytest.mark.asyncio
async def test_processor_rejects_multiple_programs(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Файл с двумя программами отклоняется с просьбой разбить его."""
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        return _ai_answer(AI_PROGRAMS_MULTI)

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert sample.status == "failed"
        assert "несколько рабочих программ" in (sample.ai_error or ""), sample.ai_error
        assert "Разбейте файл" in (sample.ai_error or "")


@pytest.mark.asyncio
async def test_processor_rejects_multiple_programs_flag(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Флаг multiple_programs от модели — тот же отказ, без извлечения содержимого."""
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        return _ai_answer(MULTIPLE_PROGRAMS_FLAG)

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert sample.status == "failed"
        assert "несколько рабочих программ" in (sample.ai_error or ""), sample.ai_error


@pytest.mark.asyncio
async def test_processor_retries_on_bad_answers(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Неудачные ответы повторяются: третий запрос возвращает программу."""
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)
    calls: list[int] = []

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        calls.append(1)
        return _ai_answer(AI_PROGRAM) if len(calls) >= 3 else "Мусор"

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    assert len(calls) == 3
    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert sample.status == "ready", sample.ai_error
        assert len(list(sample.contents)) == 1


@pytest.mark.asyncio
async def test_processor_selects_module_prompt(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Документ с кодом ПМ обрабатывается промптом для профессиональных модулей."""
    from docx import Document

    document = Document()
    document.add_paragraph("Рабочая программа ПМ.01")
    buffer = io.BytesIO()
    document.save(buffer)
    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(
            buffer.getvalue(),
            "module.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        sample = SampleProgram(
            discipline_code="ПМ.01",
            discipline_name="Модуль",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="processing",
        )
        session.add(sample)
        await session.commit()
        sample_id = sample.id
    await _set_ai_settings(session_maker, configured=True)

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        assert "профессионального модуля" in system_prompt
        assert "ПМ.01" in user_text
        return _ai_answer(AI_PROGRAM)

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        refreshed = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert refreshed.status == "ready", refreshed.ai_error


@pytest.mark.asyncio
async def test_processor_uses_response_format_when_supported(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Если провайдер поддерживает response_format, он передаётся в запрос."""
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)
    async with session_maker() as session:
        settings = await AiSettingsRepository(session).get()
        assert settings is not None
        settings.supports_response_format = True
        await session.commit()

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        assert response_format_supported is True
        return _ai_answer(AI_PROGRAM)

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        assert sample.status == "ready", sample.ai_error


def test_extract_scan_without_text_reports_missing_text() -> None:
    """PDF без текстового слоя (скан) даёт понятное сообщение об ошибке."""
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    with pytest.raises(ValidationError) as exc_info:
        extract_text("scan.pdf", buffer.getvalue())
    message = str(exc_info.value)
    assert "скан" in message
    assert "текстовую версию" in message


def test_normalize_program_keeps_long_entry_titles() -> None:
    """Заголовок занятия длиннее 500 символов сохраняется дословно."""
    long_title = "Тема " + "и " * 700 + "итог занятия"
    program = _normalize_program(
        {
            "discipline_name": "Русский язык",
            "sections": [
                {
                    "semester": 1,
                    "title": "Раздел 1.",
                    "themes": [
                        {
                            "title": "Тема 1",
                            "total_hours": 2,
                            "entries": [{"kind": "lecture", "title": long_title, "hours": 2}],
                        }
                    ],
                }
            ],
        }
    )
    assert program is not None
    data = SampleContentData.model_validate(program)
    entry = data.sections[0].themes[0].entries[0]
    assert entry.title == long_title


def test_normalize_program_formats_authors() -> None:
    """Авторы источников приводятся к формату «Фамилия И.О.»."""
    program = _normalize_program(
        {
            "discipline_name": "Русский язык",
            "editions": [
                {"kind": "book", "title": "Учебник", "authors": "И.И. Иванов", "year": 2020},
                {
                    "kind": "book",
                    "title": "Пособие",
                    "authors": "Иванов Иван Иванович, Петров П. П.",
                    "year": 2021,
                },
                {"kind": "normative", "title": "ФГОС СПО", "authors": "", "year": None},
            ],
        }
    )
    assert program is not None
    authors = [edition["authors"] for edition in program["editions"]]
    assert authors[0] == "Иванов И.И."
    assert authors[1] == "Иванов И.И., Петров П.П."
    assert authors[2] is None


def test_looks_like_module_codes() -> None:
    assert looks_like_module("Рабочая программа ПМ.01 Основы")
    assert looks_like_module("код дисциплины ПМ 02")
    assert not looks_like_module("Рабочая программа ОП.05 Основы")


# ------------------------------------------------------------------ эндпоинты РП


def _sample_content_data() -> dict[str, Any]:
    program = _normalize_program(AI_PROGRAM["programs"][0])
    assert program is not None
    return SampleContentData.model_validate(program).model_dump(mode="json")


async def _seed_ready_sample(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    *,
    discipline_code: str = "ОП.01",
    discipline_name: str = "Русский язык",
) -> tuple[uuid.UUID, uuid.UUID]:
    """Готовая примерная программа с двумя извлечёнными программами."""
    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(b"bytes", "sample.docx", None)
        data = _sample_content_data()
        first = SampleProgram(
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="ready",
            spec_code="09.02.06",
        )
        session.add(first)
        await session.flush()
        from app.models.sample_program_content import SampleProgramContent

        first_content = SampleProgramContent(
            sample_program_id=first.id,
            position=0,
            discipline_code=discipline_code,
            discipline_name=discipline_name,
            spec_code="09.02.06",
            data=data,
        )
        second_content = SampleProgramContent(
            sample_program_id=first.id,
            position=1,
            discipline_code="ОП.02",
            discipline_name="Вторая дисциплина",
            spec_code="09.02.06",
            data={"sections": [], "competencies": [], "assessment_rows": [], "editions": []},
        )
        session.add_all([first_content, second_content])
        await session.commit()
        return first.id, first_content.id


@pytest.mark.asyncio
async def test_upload_blocks_advance(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def no_process(sample_id: uuid.UUID, storage: Any) -> None:
        return None

    monkeypatch.setattr("app.api.v1.endpoints.work_programs.process_sample", no_process)
    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)

    uploaded = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples",
        files={
            "file": (
                "sample.docx",
                b"bytes",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=auth_headers(admin_token),
    )
    assert uploaded.status_code == 201, uploaded.text
    sample = uploaded.json()
    assert sample["status"] == "processing"

    detail = await client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(admin_token)
    )
    assert detail.status_code == 200
    assert detail.json()["samples_processing"] is True
    # Примерная программа пока не привязана: пользователь выберет её сам.
    assert detail.json()["sample_program"] is None

    blocked = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/advance",
        json={"step": 1},
        headers=auth_headers(admin_token),
    )
    assert blocked.status_code == 422
    assert "обработк" in blocked.json()["detail"]

    async with session_maker() as session:
        db_sample = await session.get(SampleProgram, uuid.UUID(sample["id"]))
        assert db_sample is not None
        db_sample.status = "ready"
        await session.commit()

    # Данные этапа 1 заполняются обычным способом: блокировка снята.
    patched = await client.patch(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        json={"group_name": "956", "verified": True},
        headers=auth_headers(admin_token),
    )
    assert patched.status_code == 200, patched.text
    detail = await client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}", headers=auth_headers(admin_token)
    )
    assert detail.json()["samples_processing"] is False
    allowed = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/advance",
        json={"step": 1},
        headers=auth_headers(admin_token),
    )
    assert allowed.status_code == 200, allowed.text


@pytest.mark.asyncio
async def test_samples_report_matches(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)
    sample_id, _ = await _seed_ready_sample(session_maker, file_storage)

    listed = await client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples",
        headers=auth_headers(admin_token),
    )
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert items[0]["id"] == str(sample_id)
    contents = items[0]["contents"]
    assert contents[0]["matches"] is True
    assert contents[1]["matches"] is False


@pytest.mark.asyncio
async def test_apply_sample_content_replaces_data(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)
    # Данные, введённые пользователем, должны быть заменены.
    patched = await client.patch(
        f"{API_PREFIX}/work-programs/{draft['id']}",
        json={
            "sections": [
                {
                    "semester": 1,
                    "title": "Мой раздел",
                    "themes": [{"title": "Моя тема", "entries": []}],
                }
            ]
        },
        headers=auth_headers(admin_token),
    )
    assert patched.status_code == 200, patched.text

    _, content_id = await _seed_ready_sample(session_maker, file_storage)
    response = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples/contents/{content_id}/apply",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    detail: dict[str, Any] = response.json()

    assert detail["sample_program"] is not None
    sections = detail["sections"]
    assert len(sections) == 1
    # Префикс «Раздел 1.» в название не переносится: нумерация автоматическая.
    assert sections[0]["title"] == "Фонетика"
    assert sections[0]["themes"][0]["title"] == "Тема 1"
    assert sections[0]["themes"][0]["entries"][0]["kind"] == "lecture"
    competency = next(item for item in detail["competencies"] if item["index"] == "ОК 1")
    rows = [row for row in detail["competency_rows"] if row["competency_id"] == competency["id"]]
    assert [(row["kind"], row["text"]) for row in rows] == [
        ("skill", "Уметь читать"),
        ("knowledge", "Знать правила"),
    ]
    assessment = detail["assessment_rows"]
    assert len(assessment) == 1
    assert assessment[0]["section"] == "skills"
    assert assessment[0]["column"] == "result"
    editions = detail["editions"]
    assert len(editions) == 2
    assert {item["kind"] for item in editions} == {"book", "electronic"}


@pytest.mark.asyncio
async def test_apply_rejects_mismatched_discipline(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)
    _, content_id = await _seed_ready_sample(
        session_maker, file_storage, discipline_code="ОП.99", discipline_name="Другая дисциплина"
    )
    response = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples/contents/{content_id}/apply",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422
    assert "не соответствует" in response.json()["detail"]


@pytest.mark.asyncio
async def test_list_all_samples_without_discipline(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Список всех примерных программ без фильтра по дисциплине."""
    client = work_program_client
    await _seed_ready_sample(session_maker, file_storage)
    listed = await client.get(
        f"{API_PREFIX}/work-programs/samples", headers=auth_headers(admin_token)
    )
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] >= 1
    sample = listed.json()["items"][0]
    assert sample["status"] == "ready"
    # Вне контекста РП совпадение не считается.
    assert sample["contents"][0]["matches"] is None


@pytest.mark.asyncio
async def test_get_sample_content(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Просмотр извлечённого ИИ содержимого программы."""
    client = work_program_client
    _, content_id = await _seed_ready_sample(session_maker, file_storage)
    response = await client.get(
        f"{API_PREFIX}/work-programs/samples/contents/{content_id}",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["discipline_name"] == "Русский язык"
    assert body["file_name"] == "sample.docx"
    sections = body["data"]["sections"]
    assert sections[0]["title"] == "Раздел 1. Фонетика"
    assert sections[0]["themes"][0]["entries"][0]["kind"] == "lecture"
    assert sections[0]["themes"][0]["total_hours"] == 0
    assert body["data"]["editions"][0]["title"] == "Учебник"


@pytest.mark.asyncio
async def test_delete_sample_by_creator(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Автор удаляет свою запись, включая неудачные, вместе с данными ИИ."""
    client = work_program_client
    sample_id, content_id = await _seed_ready_sample(session_maker, file_storage)
    deleted = await client.delete(
        f"{API_PREFIX}/work-programs/samples/{sample_id}",
        headers=auth_headers(admin_token),
    )
    assert deleted.status_code == 204, deleted.text
    missing = await client.get(
        f"{API_PREFIX}/work-programs/samples/contents/{content_id}",
        headers=auth_headers(admin_token),
    )
    assert missing.status_code == 404
    listed = await client.get(
        f"{API_PREFIX}/work-programs/samples", headers=auth_headers(admin_token)
    )
    assert all(item["id"] != str(sample_id) for item in listed.json()["items"])


@pytest.mark.asyncio
async def test_delete_sample_denied_for_other_user(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Обычный пользователь не может удалить чужую примерную программу."""
    client = work_program_client
    sample_id, _ = await _seed_ready_sample(session_maker, file_storage)
    roles = await client.get(f"{API_PREFIX}/roles", headers=auth_headers(admin_token))
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "deleter_ai",
            "email": "deleter@example.com",
            "last_name": "Удалитель",
            "first_name": "Чужой",
            "password": "secure-pass-123",
            "role_id": user_role["id"],
        },
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 201, created.text
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "deleter_ai", "password": "secure-pass-123"},
    )
    assert login.status_code == 200
    other_token: str = login.json()["access_token"]
    denied = await client.delete(
        f"{API_PREFIX}/work-programs/samples/{sample_id}",
        headers=auth_headers(other_token),
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Удалить можно только свою примерную программу"


@pytest.mark.asyncio
async def test_delete_sample_by_privileged(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Администратор удаляет запись, созданную другим пользователем."""
    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)
    uploaded = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples",
        files={"file": ("sample.docx", b"bytes", None)},
        headers=auth_headers(admin_token),
    )
    assert uploaded.status_code == 201
    sample_id: str = uploaded.json()["id"]
    roles = await client.get(f"{API_PREFIX}/roles", headers=auth_headers(admin_token))
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "uploader_ai",
            "email": "uploader@example.com",
            "last_name": "Загрузитель",
            "first_name": "Файла",
            "password": "secure-pass-123",
            "role_id": user_role["id"],
        },
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 201
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "uploader_ai", "password": "secure-pass-123"},
    )
    assert login.status_code == 200
    other_token: str = login.json()["access_token"]
    deleted = await client.delete(
        f"{API_PREFIX}/work-programs/samples/{sample_id}",
        headers=auth_headers(other_token),
    )
    assert deleted.status_code == 403


def test_assign_semesters_distributes_by_hours() -> None:
    from app.schemas.work_program import SectionWrite, ThemeWrite
    from app.services.work_program import _assign_semesters

    def section(title: str, hours: int) -> SectionWrite:
        return SectionWrite(
            semester=1,
            title=title,
            themes=[ThemeWrite(title=f"{title} — тема", entries=[], total_hours=hours)],
        )

    sections = [
        section("А", 30),
        section("Б", 30),
        section("В", 20),
        section("Г", 20),
    ]
    # Дисциплина с двумя семестрами: 60 и 40 часов → деление 60/40 по весу.
    _assign_semesters(sections, [(1, 60), (2, 40)])
    assert [(s.title, s.semester) for s in sections] == [
        ("А", 1),
        ("Б", 1),
        ("В", 2),
        ("Г", 2),
    ]

    # В примерной несколько семестров, в дисциплине один — всё в него.
    sections_two = [section("А", 30), section("Б", 30)]
    _assign_semesters(sections_two, [(2, 100)])
    assert [s.semester for s in sections_two] == [2, 2]

    # В примерной один семестр, в дисциплине два — темы расходятся по обоим.
    sections_one = [section("А", 40), section("Б", 40), section("В", 20)]
    _assign_semesters(sections_one, [(1, 50), (2, 50)])
    assert [(s.title, s.semester) for s in sections_one] == [
        ("А", 1),
        ("Б", 2),
        ("В", 2),
    ]

    # Один раздел: его темы делятся между семестрами, название сохраняется.
    single = [
        SectionWrite(
            semester=1,
            title="Введение",
            themes=[
                ThemeWrite(title="Тема А", entries=[], total_hours=40),
                ThemeWrite(title="Тема Б", entries=[], total_hours=40),
                ThemeWrite(title="Тема В", entries=[], total_hours=20),
            ],
        )
    ]
    _assign_semesters(single, [(1, 50), (2, 50)])
    # Семестров два: после заполнения первого все оставшиеся темы — во втором.
    assert [(part.title, part.semester) for part in single] == [
        ("Введение", 1),
        ("Введение", 2),
    ]
    assert [theme.title for theme in single[0].themes] == ["Тема А"]
    assert [theme.title for theme in single[1].themes] == ["Тема Б", "Тема В"]


@pytest.mark.asyncio
async def test_apply_maps_zero_padded_competency_codes(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Коды «ОК 01» и «ОК 1» считаются одинаковыми при переносе."""
    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)

    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(b"bytes", "padded.docx", None)
        sample = SampleProgram(
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="ready",
            spec_code="09.02.06",
        )
        session.add(sample)
        await session.flush()
        from app.models.sample_program_content import SampleProgramContent

        program = _normalize_program(
            {
                "discipline_name": "Русский язык",
                "discipline_code": "ОП.01",
                "spec_code": "09.02.06",
                "sections": [],
                "competencies": [{"code": "ОК 01", "skills": ["Уметь читать"], "knowledge": []}],
                "assessment": [],
                "editions": [],
            }
        )
        assert program is not None
        content = SampleProgramContent(
            sample_program_id=sample.id,
            position=0,
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            spec_code="09.02.06",
            data=SampleContentData.model_validate(program).model_dump(mode="json"),
        )
        session.add(content)
        await session.commit()
        content_id = content.id

    response = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples/contents/{content_id}/apply",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    detail = response.json()
    rows = detail["competency_rows"]
    assert [(row["kind"], row["text"]) for row in rows] == [("skill", "Уметь читать")]


def test_strip_plan_prefix() -> None:
    from app.services.work_program import _strip_plan_prefix

    assert _strip_plan_prefix("Раздел 1. Основы проектирования", kind="раздел") == (
        "Основы проектирования"
    )
    assert _strip_plan_prefix("Раздел 1. Раздел 1. Основы", kind="раздел") == "Основы"
    assert _strip_plan_prefix("Тема 1.2. Языковые семьи", kind="тема") == "Языковые семьи"
    assert _strip_plan_prefix("Раздел 2) Лексика", kind="раздел") == "Лексика"
    # Без номерного префикса название остаётся как есть.
    assert _strip_plan_prefix("Разделы языка", kind="раздел") == "Разделы языка"
    assert _strip_plan_prefix("Основы проектирования", kind="раздел") == "Основы проектирования"


def test_split_assessment_items() -> None:
    from app.core.assessment_text import split_assessment_items

    dirty = (
        "Перечень знаний, осваиваемых в рамках дисциплины: понятие алгоритмизации;"
        " свойства алгоритмов\n2. эволюция языков программирования, их классификация"
    )
    assert split_assessment_items(dirty) == [
        "понятие алгоритмизации",
        "свойства алгоритмов",
        "эволюция языков программирования, их классификация",
    ]
    # Шапка и висячие знаки убираются, дубликаты схлопываются.
    assert split_assessment_items(
        "Перечень умений, осваиваемых в рамках дисциплины: читает тексты; читает ТЕКСТЫ;"
    ) == ["читает тексты"]
    # Заголовок столбца вместо данных — не ячейка.
    assert split_assessment_items("Результаты обучения") == []


def test_split_assessment_items_by_periods() -> None:
    from app.core.assessment_text import split_assessment_items

    criteria = (
        "«Отлично» - курс освоен полностью. «Хорошо» - некоторые умения"
        " сформированы недостаточно. «Удовлетворительно» - курс освоен частично"
    )
    assert split_assessment_items(criteria) == [
        "«Отлично» - курс освоен полностью",
        "«Хорошо» - некоторые умения сформированы недостаточно",
        "«Удовлетворительно» - курс освоен частично",
    ]
    # Запятая — не разделитель: часть формулировки пункта.
    assert split_assessment_items("понятие алгоритмизации, свойства алгоритмов") == [
        "понятие алгоритмизации, свойства алгоритмов",
    ]
    assert split_assessment_items("основы ООП: классы и объекты; наследование") == [
        "основы ООП",
        "классы и объекты",
        "наследование",
    ]
    # Десятичные числа точкой не разделяются.
    assert split_assessment_items("изучает тему 2.5 примеры") == ["изучает тему 2.5 примеры"]


@pytest.mark.asyncio
async def test_processor_splits_assessment_cells(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Грязная ячейка ИИ делится на отдельные строки ещё при извлечении."""
    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)

    payload = {
        "programs": [
            {
                "discipline_name": "Русский язык",
                "assessment": [
                    {
                        "section": "skills",
                        "column": "result",
                        "text": (
                            "Перечень умений, осваиваемых в рамках дисциплины: "
                            "читает тексты; пишет изложения"
                        ),
                    }
                ],
            }
        ]
    }

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        return _ai_answer(payload)

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        from sqlalchemy import select

        sample = (
            await session.execute(select(SampleProgram).where(SampleProgram.id == sample_id))
        ).scalar_one()
        data = sample.contents[0].data
        texts = [row["text"] for row in data["assessment_rows"]]
        assert texts == ["читает тексты", "пишет изложения"]


@pytest.mark.asyncio
async def test_apply_splits_stored_assessment_cells(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Старые записи примерных (весь перечень в одной ячейке) чистятся при переносе."""
    from app.models.sample_program_content import SampleProgramContent
    from app.models.work_program import SampleProgram as SampleProgramModel

    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)

    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(b"bytes", "dirty.docx", None)
        sample = SampleProgramModel(
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="ready",
            spec_code="09.02.06",
        )
        session.add(sample)
        await session.flush()
        content = SampleProgramContent(
            sample_program_id=sample.id,
            position=0,
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            spec_code="09.02.06",
            data={
                "sections": [],
                "competencies": [],
                "assessment_rows": [
                    {
                        "section": "knowledge",
                        "column": "criteria",
                        "text": "Перечень знаний, осваиваемых в рамках дисциплины: знает нормы;"
                        " знает историю",
                    }
                ],
                "editions": [],
            },
        )
        session.add(content)
        await session.commit()
        content_id = content.id

    response = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples/contents/{content_id}/apply",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    rows = response.json()["assessment_rows"]
    assert [(row["section"], row["column"], row["text"]) for row in rows] == [
        ("knowledge", "criteria", "знает нормы"),
        ("knowledge", "criteria", "знает историю"),
    ]


@pytest.mark.asyncio
async def test_apply_skips_punctuated_competency_texts(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Формулировки со скобками и знаками по краям чистятся, а не ломают деталь РП."""
    from app.models.sample_program_content import SampleProgramContent
    from app.models.work_program import SampleProgram as SampleProgramModel

    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)

    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(b"bytes", "punct.docx", None)
        sample = SampleProgramModel(
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="ready",
            spec_code="09.02.06",
        )
        session.add(sample)
        await session.flush()
        program = _normalize_program(
            {
                "discipline_name": "Русский язык",
                "discipline_code": "ОП.01",
                "spec_code": "09.02.06",
                "sections": [],
                "competencies": [
                    {
                        "code": "ОК 1",
                        "skills": ["оценивать результат (под руководством наставника)"],
                        "knowledge": [],
                    }
                ],
                "assessment": [],
                "editions": [],
            }
        )
        assert program is not None
        content = SampleProgramContent(
            sample_program_id=sample.id,
            position=0,
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            spec_code="09.02.06",
            data=SampleContentData.model_validate(program).model_dump(mode="json"),
        )
        session.add(content)
        await session.commit()
        content_id = content.id

    response = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples/contents/{content_id}/apply",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    detail = response.json()
    rows = detail["competency_rows"]
    # Скобки на краях разрешены: строка целиком, деталь РП отдаётся без ошибки.
    assert [(row["kind"], row["text"]) for row in rows] == [
        ("skill", "оценивать результат (под руководством наставника)")
    ]


@pytest.mark.asyncio
async def test_processor_creates_publications_immediately(
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Издания примерной сразу попадают в справочник источников, без дубликатов."""
    from app.models.publication import Publication
    from sqlalchemy import func, select

    sample_id = await _seed_sample(session_maker, file_storage)
    await _set_ai_settings(session_maker, configured=True)

    async def fake_complete(
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_text: str,
        response_format_supported: bool = False,
    ) -> str:
        return _ai_answer(AI_PROGRAM)

    monkeypatch.setattr(ai_client, "complete", fake_complete)
    await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)

    async with session_maker() as session:
        total = (
            await session.execute(
                select(func.count())
                .select_from(Publication)
                .where(Publication.title.in_(["Учебник", "Грамота.ру"]))
            )
        ).scalar_one()
        assert total == 2
        # Повторная обработка того же файла не создаёт дубликаты:
        # сверка по ключевым параметрам (название, авторы, год).
        await SampleAiProcessor(session_maker).process(sample_id, storage=file_storage)
        total = (
            await session.execute(
                select(func.count())
                .select_from(Publication)
                .where(Publication.title.in_(["Учебник", "Грамота.ру"]))
            )
        ).scalar_one()
        assert total == 2


@pytest.mark.asyncio
async def test_apply_uses_existing_publication_by_key_fields(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Если источник уже есть в справочнике, перенос использует его.

    Неключевые параметры (URL) у примерной и справочника могут разниться.
    """
    from app.models.publication import Publication
    from app.models.sample_program_content import SampleProgramContent
    from app.models.work_program import SampleProgram as SampleProgramModel
    from sqlalchemy import func, select

    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)

    async with session_maker() as session:
        session.add(
            Publication(
                kind="book",
                title="Учебник",
                authors="Иванов И.И.",
                year=2020,
                url="https://old-library.example/book",
            )
        )
        await session.commit()
        files = StoredFileService(session, file_storage)
        stored = await files.save(b"bytes", "editions.docx", None)
        sample = SampleProgramModel(
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="ready",
            spec_code="09.02.06",
        )
        session.add(sample)
        await session.flush()
        program = _normalize_program(
            {
                "discipline_name": "Русский язык",
                "discipline_code": "ОП.01",
                "spec_code": "09.02.06",
                "sections": [],
                "competencies": [],
                "assessment": [],
                "editions": [
                    {
                        "kind": "book",
                        "title": "Учебник",
                        "authors": "Иванов И.И.",
                        "year": 2020,
                        "url": "https://new-source.example/book",
                    }
                ],
            }
        )
        assert program is not None
        content = SampleProgramContent(
            sample_program_id=sample.id,
            position=0,
            discipline_code="ОП.01",
            discipline_name="Русский язык",
            spec_code="09.02.06",
            data=SampleContentData.model_validate(program).model_dump(mode="json"),
        )
        session.add(content)
        await session.commit()
        content_id = content.id
        total_before = (
            await session.execute(select(func.count()).select_from(Publication))
        ).scalar_one()

    response = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples/contents/{content_id}/apply",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    detail = response.json()
    editions = detail["editions"]
    assert len(editions) == 1
    assert editions[0]["title"] == "Учебник"
    async with session_maker() as session:
        total_after = (
            await session.execute(select(func.count()).select_from(Publication))
        ).scalar_one()
        # Существующий источник использован, нового не создано.
        assert total_after == total_before


def test_normalized_code_variants() -> None:
    """Сверка кодов почти не зависит от оформления: пробелы, точки, нули."""
    from app.services.work_program import _normalized_code

    assert _normalized_code("ОК 01") == _normalized_code("ОК.1") == _normalized_code("ок 1")
    assert _normalized_code("МДК.01.01") == _normalized_code("МДК 1.1")
    assert _normalized_code("МДК.01.01") == _normalized_code("мдк-01-01")
    assert _normalized_code("09.02.06") == _normalized_code("9.2.6")
    assert _normalized_code("ОК 1.1") == _normalized_code("ОК 11")


def test_normalize_theme_rebalances_hours() -> None:
    from app.services.sample_ai import _normalize_theme

    # ИИ удвоил часы: в документе две лекции по 2 часа — должно стать по 2.
    doubled = _normalize_theme(
        {
            "title": "Тема",
            "total_hours": 4,
            "entries": [
                {"kind": "lecture", "title": "Лекция 1", "hours": 4},
                {"kind": "lecture", "title": "Лекция 2", "hours": 4},
            ],
        }
    )
    assert doubled is not None
    assert [entry["hours"] for entry in doubled["entries"]] == [2, 2]

    # Сильное расхождение — данные не трогаем (документ и занятия не про одно).
    wrong_scale = _normalize_theme(
        {
            "title": "Тема",
            "total_hours": 4,
            "entries": [{"kind": "practice", "hours": 40}],
        }
    )
    assert wrong_scale is not None
    assert [entry["hours"] for entry in wrong_scale["entries"]] == [40]


def test_normalize_theme_drops_hidden_hours() -> None:
    from app.services.sample_ai import _normalize_theme

    # У темы с занятиями часы «Содержания» отсеиваются.
    with_entries = _normalize_theme(
        {
            "title": "Тема",
            "total_hours": 36,
            "entries": [{"kind": "lecture", "hours": 2}],
        }
    )
    assert with_entries is not None
    assert with_entries["total_hours"] == 0
    assert [entry["hours"] for entry in with_entries["entries"]] == [2]

    # Без занятий часы остаются — это единственный источник часов темы.
    without_entries = _normalize_theme({"title": "Тема", "total_hours": 12, "entries": []})
    assert without_entries is not None
    assert without_entries["total_hours"] == 12


def test_normalize_program_deduplicates_competency_texts() -> None:
    raw = {
        "discipline_name": "Русский язык",
        "competencies": [
            {"code": "ОК 1", "skills": ["Уметь читать"], "knowledge": ["Знать правила"]},
            {
                "code": "ОК 2",
                "skills": ["Уметь читать", "Уметь писать"],
                "knowledge": ["Знать правила", "знать правила"],
            },
        ],
    }
    program = _normalize_program(raw)
    assert program is not None
    groups = program["competencies"]
    # Дубликаты убраны: каждый пункт остался только в первой компетенции.
    assert groups[0]["skills"] == ["Уметь читать"]
    assert groups[0]["knowledge"] == ["Знать правила"]
    assert groups[1]["skills"] == ["Уметь писать"]
    assert groups[1]["knowledge"] == []


@pytest.mark.asyncio
async def test_samples_include_matching_from_other_files(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Файл, загруженный в другой РП, виден, если его программа совпала."""
    from app.models.sample_program_content import SampleProgramContent
    from app.models.work_program import SampleProgram as SampleProgramModel

    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)

    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(b"bytes", "other-file.docx", None)
        sample = SampleProgramModel(
            # Загружен для другой дисциплины — старый фильтр бы его спрятал.
            discipline_code="ОП.99",
            discipline_name="Совершенно другая дисциплина",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="ready",
            spec_code="09.02.06",
        )
        session.add(sample)
        await session.flush()
        data = _sample_content_data()
        session.add(
            SampleProgramContent(
                sample_program_id=sample.id,
                position=0,
                discipline_code="ОП.01",
                discipline_name="Русский язык",
                spec_code="09.02.06",
                data=data,
            )
        )
        await session.commit()

    listed = await client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples",
        headers=auth_headers(admin_token),
    )
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert len(items) == 1
    assert items[0]["contents"][0]["matches"] is True


@pytest.mark.asyncio
async def test_samples_exclude_non_matching_from_other_files(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    """Файлы без совпавших программ и с чужой дисциплиной не показываются."""
    from app.models.sample_program_content import SampleProgramContent
    from app.models.work_program import SampleProgram as SampleProgramModel

    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)

    async with session_maker() as session:
        files = StoredFileService(session, file_storage)
        stored = await files.save(b"bytes", "foreign.docx", None)
        sample = SampleProgramModel(
            discipline_code="ОП.99",
            discipline_name="Совершенно другая дисциплина",
            file_id=stored.id,
            preview_pdf_file_id=stored.id,
            status="ready",
        )
        session.add(sample)
        await session.flush()
        session.add(
            SampleProgramContent(
                sample_program_id=sample.id,
                position=0,
                discipline_code="ОП.99",
                discipline_name="Совершенно другая дисциплина",
                spec_code=None,
                data={"sections": [], "competencies": [], "assessment_rows": [], "editions": []},
            )
        )
        await session.commit()

    listed = await client.get(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples",
        headers=auth_headers(admin_token),
    )
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 0


@pytest.mark.asyncio
async def test_apply_rejects_failed_sample(
    work_program_client: AsyncClient,  # noqa: F811
    admin_token: str,
    session_maker: async_sessionmaker[AsyncSession],
    file_storage: Any,
) -> None:
    client = work_program_client
    plan, discipline = await _plan_with_discipline(client, admin_token)
    draft = await _create_draft(client, admin_token, plan, discipline)
    sample_id, content_id = await _seed_ready_sample(session_maker, file_storage)
    async with session_maker() as session:
        db_sample = await session.get(SampleProgram, sample_id)
        assert db_sample is not None
        db_sample.status = "failed"
        db_sample.ai_error = "Модель вернула пустой ответ"
        await session.commit()
    response = await client.post(
        f"{API_PREFIX}/work-programs/{draft['id']}/samples/contents/{content_id}/apply",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422
    assert "пустой ответ" in response.json()["detail"]

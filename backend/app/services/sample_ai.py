"""Обработка загруженных примерных программ ИИ.

Файл разбирается в текст, отправляется в OpenAI-совместимую модель,
ответ превращается в запись SampleProgramContent. Файл должен содержать
ровно одну рабочую программу: файлы с несколькими программами
отклоняются с просьбой разбить их.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.assessment_text import split_assessment_items
from app.core.author_text import normalize_authors
from app.core.document_text import extract_text
from app.core.exceptions import AppError
from app.db.session import async_session_maker
from app.models.publication import Publication
from app.models.sample_program_content import SampleProgramContent
from app.models.work_program import SampleProgram
from app.repositories.ai_settings import AiSettingsRepository
from app.repositories.publication import PublicationRepository
from app.repositories.sample_program import SampleProgramRepository
from app.schemas.work_program import (
    SAMPLE_STATUS_FAILED,
    SAMPLE_STATUS_READY,
    SampleContentData,
)
from app.services import ai_client
from app.services.stored_file import StoredFileService
from app.storage import FileStorage

logger = logging.getLogger(__name__)

# Число попыток запроса к ИИ: ответ модели недетерминирован даже при
# temperature = 0, поэтому неудачный разбор повторяется.
_MAX_ATTEMPTS = 3

# Код профессионального модуля в тексте документа («ПМ.01», «ПМ 01»).
_MODULE_CODE = re.compile(r"\bПМ\s*\.?\s*\d+", re.IGNORECASE)


def looks_like_module(text: str) -> bool:
    """Документ описывает профессиональный модуль: в коде дисциплины есть «ПМ»."""
    return bool(_MODULE_CODE.search(text))


def _multiple_programs_message(count: int | None) -> str:
    """Текст отказа для файла с несколькими рабочими программами."""
    found = (
        f"В файле найдено несколько рабочих программ ({count})."
        if count is not None
        else "В файле найдено несколько рабочих программ."
    )
    return f"{found} Разбейте файл — по одной программе в каждом — и загрузите снова"


_PROMPT_HEADER = (
    "Ты — ассистент методиста колледжа. Извлеки из документа рабочую программу "
    "и верни строго JSON без пояснений и без markdown-разметки по схеме:"
)

_PROMPT_SCHEME = """{
  "multiple_programs": false,
  "programs": [
    {
      "discipline_code": "строковый индекс дисциплины или null",
      "discipline_name": "название дисциплины",
      "spec_code": "код специальности (например 13.02.11) или null",
      "sections": [
        {
          "semester": 1,
          "title": "название раздела",
          "themes": [
            {
              "title": "название темы",
              "content": "содержание темы или пусто",
              "total_hours": 0,
              "entries": [
                {"kind": "lecture", "title": "название занятия или null", "hours": 2}
              ]
            }
          ]
        }
      ],
      "competencies": [
        {"code": "ОК 01", "skills": ["умение 1"], "knowledge": ["знание 1"]}
      ],
      "assessment": [
        {"section": "skills", "column": "result", "text": "текст"}
      ],
      "editions": [
        {"kind": "book", "title": "название", "authors": "авторы",
         "year": 2020, "url": "https://..."}
      ]
    }
  ]
}"""
_PROMPT_RULES = """Правила:

1. Файл должен содержать ровно одну рабочую программу. Если в файле несколько отдельных рабочих программ (например, несколько приложений к примерной образовательной программе), не извлекай их содержимое и верни строго {"multiple_programs": true} без других полей. Одна программа с несколькими разделами, темами и МДК внутри — это одна программа, её извлекай полностью.

2. discipline_code — код дисциплины или профессионального модуля. Ищи шаблоны вида «ОП.05», «СГ.01», «ПМ.01», «МДК.01.01» и т.п. в заголовке программы или на титульном листе. Если код не указан, верни null.

3. discipline_name — название дисциплины или модуля без кода. Например, для «ОП.05 Основы проектирования баз данных» discipline_name = «Основы проектирования баз данных».

4. spec_code — код специальности в формате XX.XX.XX (например, 09.02.06, 44.02.02). Ищи на титульном листе или в тексте программы. Если не указан, верни null.

5. entry kind — только одно из значений:
   - lecture — лекционные/теоретические занятия;
   - practice — практические занятия;
   - lab — лабораторные занятия;
   - self_study — самостоятельная работа.
Другие значения запрещены. Строки «Курсовая работа (проект)», «Консультации», «Промежуточная аттестация» занятиями не считаются.

6. hours — целое число часов. Если часы не указаны, ставь 0.

7. semester — целое число от 1 до 12. Если в документе семестр явно не указан, ставь 1 для всех разделов. Если семестр указан (например, «1 семестр», «2 семестр»), используй его. Если программа разбита на несколько семестров, создавай отдельные разделы для каждого семестра.

8. sections — разделы программы. Если в документе разделы не выделены, создай один раздел с title = «Содержание учебной дисциплины» и semester по правилу 7. В title раздела включай его номер и название, например «Раздел 1. Основы проектирования баз данных».

9. themes — темы внутри раздела. В title темы включай её номер и название, например «Тема 1.1. Основные понятия теории проектирования баз данных».

10. total_hours темы — сумма часов всех entries в теме. Если в документе для темы указана общая сумма, используй её, но проверь, что она равна сумме entries. При расхождении приоритет отдавай сумме entries. Часы должны быть указаны только в entries: система не учитывает total_hours у тем, у которых есть занятия. Обязательно перепроверь себя перед ответом: часы каждого занятия — ровно те, что указаны в документе для этого занятия (если в документе две лекции по 2 часа, у каждой должно быть 2, а не 4), а сумма hours всех entries темы — равна часам этой темы в документе. Если нашёл расхождение — исправь и перепроверь ещё раз.

11. content темы — текстовое описание дидактических единиц, если оно представлено отдельно от занятий (например, абзац «Содержание учебного материала» без часов). Если каждая дидактическая единица имеет часы, считай её отдельным занятием (entry) с kind = lecture (или другим подходящим из правила 5), а content оставляй пустым.

12. title занятия — точная копия названия занятия из документа, какой бы длинной она ни была: преподаватель вправе поместить в одном занятии десятки тем и пунктов, а на занятие может выделяться больше 2 часов. Не переформулируй, не сокращай и не разбивай такой заголовок на несколько занятий.

13. Если в документе после перечисления тем есть итоговые строки «Самостоятельная работа обучающихся», «Курсовая работа (проект)», «Консультации», «Промежуточная аттестация» и т.п., не относись их к последней теме и не извлекай их как темы или занятия: их часы заполняются отдельно по учебному плану, а не через тематический план.

14. competencies: коды компетенций (ОК, ПК) с их умениями (skills) и знаниями (knowledge) из раздела программы.
    - Умения — что студент должен УМЕТЬ делать (формулировки со словом «уметь» или инфинитивные конструкции: «интерпретировать», «устанавливать» и т.п.).
    - Знания — что он должен ЗНАТЬ (формулировки со словом «знать» или существительные: «основы построения», «особенности систем» и т.п.).
    - Не смешивай умения и знания и не дублируй один пункт: каждый пункт попадает ровно в один список ровно у одной записи competencies.
    - Если в таблице одна ячейка содержит несколько кодов компетенций (например, «ОК 01, ОК 02, ОК 05, ОК 09, ПК 3.1, ПК 3.2, ПК 3.3, ПК 3.4») и общий список умений/знаний, сам реши и разбей значения из этой ячейки: создай отдельную запись competencies для каждого кода и распредели умения/знания между ними по смыслу (какие умения и знания к какой компетенции относятся). Не создавай одну запись с перечислением кодов через запятую и не дублируй один и тот же пункт во всех записях: каждый пункт попадает ровно в один список ровно у одной записи.
    - Если для разных компетенций указаны разные умения/знания, создавай отдельные записи для каждой компетенции.

15. assessment: строки раздела «Контроль и оценка». Каждый пункт — отдельный элемент массива. Не объединяй несколько пунктов в одну строку, дели их по маркерам списка, точкам с запятой или точкам, если это отдельные законченные формулировки.
    - section — всегда одно из значений «skills» (умения) или «knowledge» (знания), null запрещён.
    - column — «result» (результаты обучения), «criteria» (критерии оценки), «method» (методы/средства оценки).
    - Не пиши шапки таблицы («Перечень умений, осваиваемых в рамках дисциплины», «Перечень знаний...»), номера пунктов и знаки препинания в начале или в конце ячейки.
    - Если критерии оценки представлены общим текстом с уровнями («Отлично — ...», «Хорошо — ...» и т.д.), разбей их на отдельные элементы с column = «criteria».
    - Если методы оценки перечислены через точку или точку с запятой, разбей их на отдельные элементы с column = «method».
    - Если таблица критериев или методов общая для умений и знаний, создай строки для обоих разделов (skills и knowledge).

16. editions: список литературы.
    - kind = «normative» — нормативные документы (ФГОС, ГОСТ, законы, приказы).
    - kind = «book» — книги и учебники (в том числе электронные версии книг с URL).
    - kind = «article» — статьи.
    - kind = «electronic» — интернет-ресурсы, не являющиеся книгами (например, сайты, порталы).
    - authors — авторы через запятую. Если авторов нет, пустая строка.
    - year — год издания (целое число). Если не указан, null.
    - url — ссылка, если есть. Иначе null.

17. Исправляй орфографические и пунктуационные ошибки в текстах ячеек, сохраняя смысл и профессиональную терминологию. Приводи все формулировки к единому стилю: начинай с заглавной буквы, без кавычек и нумерации в начале.

18. Если в файле нет рабочих программ, верни {"programs": []}."""  # noqa: E501

_PROMPT_MODULE_RULES = """Правила для профессионального модуля:

- discipline_code — код модуля вида «ПМ.01»; discipline_name — название модуля без кода.
- Разделы формируй по структуре модуля: сохраняй коды МДК (междисциплинарных курсов) в названиях разделов или тем, например «МДК.01.01 Основы ...».
- Учебная и производственная практика модуля — разделы с занятиями kind = practice; не пропускай их.
- Компетенции (ОК, ПК) относятся ко всему модулю: извлеки их все с умениями и знаниями."""  # noqa: E501

_PROMPT_TAIL = "Возвращай только JSON, без пояснений и без markdown-разметки."


def system_prompt(*, for_module: bool = False) -> str:
    """Системный промпт извлечения рабочей программы; для модулей — с правилами ПМ."""
    parts = [_PROMPT_HEADER, _PROMPT_SCHEME, _PROMPT_RULES]
    if for_module:
        parts.append(_PROMPT_MODULE_RULES)
    parts.append(_PROMPT_TAIL)
    return "\n\n".join(parts)


SYSTEM_PROMPT = system_prompt(for_module=False)
SYSTEM_PROMPT_MODULE = system_prompt(for_module=True)


def _trunc(value: Any, limit: int) -> str:
    if value is None:
        return ""
    text = " ".join(str(value).split())
    return text[:limit].strip()


def _int(value: Any, default: int = 0) -> int:
    try:
        return max(0, int(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


_ENTRY_KINDS = {
    "lecture": "lecture",
    "лекция": "lecture",
    "лекции": "lecture",
    "теория": "lecture",
    "практика": "practice",
    "практическое": "practice",
    "practice": "practice",
    "лабораторное": "lab",
    "лабораторная": "lab",
    "lab": "lab",
    "самостоятельная": "self_study",
    "self_study": "self_study",
    "self-study": "self_study",
}

_EDITION_KINDS = {
    "book": "book",
    "книга": "book",
    "учебник": "book",
    "article": "article",
    "статья": "article",
    "electronic": "electronic",
    "электронный": "electronic",
    "интернет-ресурс": "electronic",
    "интернет ресурс": "electronic",
    "normative": "normative",
    "нормативный": "normative",
    "нормативные": "normative",
}

_ASSESSMENT_SECTIONS = {
    "skills": "skills",
    "умения": "skills",
    "knowledge": "knowledge",
    "знания": "knowledge",
}

_ASSESSMENT_COLUMNS = {
    "result": "result",
    "результаты": "result",
    "результаты обучения": "result",
    "criteria": "criteria",
    "критерии": "criteria",
    "критерии оценки": "criteria",
    "method": "method",
    "методы": "method",
    "методы оценки": "method",
}


def _entry_kind(value: Any) -> str | None:
    text = _trunc(value, 50).lower().rstrip(".")
    return _ENTRY_KINDS.get(text)


def _edition_kind(value: Any) -> str | None:
    text = _trunc(value, 50).lower().rstrip(".")
    return _EDITION_KINDS.get(text)


def _rebalance_hours(entries: list[dict[str, Any]], total: int) -> None:
    """Сверка часов: сумма занятий должна равняться часам темы из документа.

    Если ИИ распределил часы неверно (например, указал по 4 часа вместо
    по 2), перераспределяем пропорционально методом наибольшего остатка.
    При сильном расхождении (документ и занятия не про одно) не трогаем.
    """
    current = sum(entry["hours"] for entry in entries)
    if total <= 0 or current <= 0 or current == total:
        return
    scale = total / current
    if not 0.25 <= scale <= 4:
        return
    exact = [entry["hours"] * scale for entry in entries]
    distributed = [int(value) for value in exact]
    remainder = total - sum(distributed)
    order = sorted(
        range(len(entries)), key=lambda index: exact[index] - distributed[index], reverse=True
    )
    for index in order[:remainder]:
        distributed[index] += 1
    for entry, hours in zip(entries, distributed, strict=True):
        entry["hours"] = max(0, hours)


def _normalize_theme(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    title = _trunc(raw.get("title"), 500)
    if not title:
        return None
    content = _trunc(raw.get("content"), 5000) or None
    entries: list[dict[str, Any]] = []
    for entry in raw.get("entries") or []:
        if not isinstance(entry, dict):
            continue
        kind = _entry_kind(entry.get("kind"))
        if kind is None:
            continue
        entries.append(
            {
                "kind": kind,
                "title": _trunc(entry.get("title"), 10_000) or None,
                "hours": _int(entry.get("hours")),
            }
        )
    competency_codes = [
        _trunc(code, 100) for code in (raw.get("competency_codes") or []) if _trunc(code, 100)
    ]
    total_hours = _int(raw.get("total_hours"))
    if entries:
        # Часы документа — только в занятиях: сверяем сумму и правим,
        # если ИИ распределил часы неверно (перепроверка его работы).
        _rebalance_hours(entries, total_hours)
        total_hours = 0
    return {
        "title": title,
        "content": content,
        "total_hours": total_hours,
        "competency_codes": competency_codes[:50],
        "entries": entries,
    }


def _normalize_section(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    themes = [
        theme
        for theme in (_normalize_theme(item) for item in (raw.get("themes") or []))
        if theme is not None
    ]
    semester = _int(raw.get("semester"), 1)
    return {
        "semester": min(max(semester, 1), 12),
        "title": _trunc(raw.get("title"), 500),
        "themes": themes,
    }


def _normalize_program(raw: Any) -> dict[str, Any] | None:
    """Привести ответ ИИ к формату SampleContentData или отбросить программу."""
    if not isinstance(raw, dict):
        return None
    discipline_name = _trunc(raw.get("discipline_name"), 500)
    if not discipline_name:
        return None
    sections = [
        section
        for section in (_normalize_section(item) for item in (raw.get("sections") or []))
        if section is not None
    ]
    competencies: list[dict[str, Any]] = []
    seen_texts: set[str] = set()

    def _take_texts(values: Any) -> list[str]:
        """Один пункт умения/знания относится только к одной компетенции."""
        result: list[str] = []
        for text in values or []:
            normalized = _trunc(text, 2000)
            if not normalized:
                continue
            key = normalized.lower()
            if key in seen_texts:
                continue
            seen_texts.add(key)
            result.append(normalized)
        return result

    for group in raw.get("competencies") or []:
        if not isinstance(group, dict):
            continue
        code = _trunc(group.get("code"), 50)
        if not code:
            continue
        competencies.append(
            {
                "code": code,
                "skills": _take_texts(group.get("skills"))[:20],
                "knowledge": _take_texts(group.get("knowledge"))[:20],
            }
        )
    assessment: list[dict[str, Any]] = []
    for row in raw.get("assessment") or []:
        if not isinstance(row, dict):
            continue
        section = _ASSESSMENT_SECTIONS.get(_trunc(row.get("section"), 50).lower().rstrip("."))
        column = _ASSESSMENT_COLUMNS.get(_trunc(row.get("column"), 50).lower().rstrip("."))
        if section is None or column is None:
            continue
        # Каждый пункт — отдельная ячейка: ИИ (и документы) часто пишут
        # перечень целиком в одну строку, здесь он делится и очищается.
        for item in split_assessment_items(_trunc(row.get("text"), 8000)):
            assessment.append({"section": section, "column": column, "text": item[:2000]})
    editions: list[dict[str, Any]] = []
    for item in raw.get("editions") or []:
        if not isinstance(item, dict):
            continue
        title = _trunc(item.get("title"), 2000)
        if not title:
            continue
        year = _int(item.get("year")) or None
        editions.append(
            {
                "kind": _edition_kind(item.get("kind")) or "book",
                "title": title,
                # Авторы всегда в едином формате «Фамилия И.О.»,
                # как бы они ни были записаны в файле.
                "authors": normalize_authors(_trunc(item.get("authors"), 2000)) or None,
                "title_info": _trunc(item.get("title_info"), 2000) or None,
                "place": _trunc(item.get("place"), 500) or None,
                "publisher": _trunc(item.get("publisher"), 500) or None,
                "year": year if year is not None and year >= 1000 and year <= 2100 else None,
                "pages": _trunc(item.get("pages"), 100) or None,
                "url": _trunc(item.get("url"), 2000) or None,
            }
        )
    spec_code = _trunc(raw.get("spec_code"), 50) or None
    discipline_code = _trunc(raw.get("discipline_code"), 50) or None
    return {
        "discipline_name": discipline_name,
        "discipline_code": discipline_code,
        "spec_code": spec_code,
        "sections": sections,
        "competencies": competencies,
        "assessment_rows": assessment,
        "editions": editions,
    }


def parse_ai_json(content: str) -> dict[str, Any]:
    """Разобрать ответ модели: отрезает пояснения и markdown-ограждения."""
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("В ответе ИИ нет JSON")
    payload = json.loads(text[start : end + 1])
    if not isinstance(payload, dict):
        raise ValueError("Ответ ИИ не является объектом")
    return payload


class SampleAiProcessor:
    """Фоновая обработка одного файла примерных программ."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def process(self, sample_id: uuid.UUID, *, storage: FileStorage) -> None:
        async with self._session_factory() as session:
            files = StoredFileService(session, storage)
            samples = SampleProgramRepository(session)
            try:
                await self._run(sample_id, session, files, samples)
            except AppError as error:
                await self._fail(session, samples, sample_id, str(error))
            except Exception:
                logger.exception("Ошибка обработки примерной программы ИИ")
                await self._fail(session, samples, sample_id, "Внутренняя ошибка обработки ИИ")

    async def _run(
        self,
        sample_id: uuid.UUID,
        session: AsyncSession,
        files: StoredFileService,
        samples: SampleProgramRepository,
    ) -> None:
        sample = await samples.get_by_id(sample_id)
        if sample is None:
            return
        settings = await AiSettingsRepository(session).get()
        if settings is None or not (settings.base_url and settings.model):
            self._mark(sample, SAMPLE_STATUS_FAILED, "Настройки ИИ не заданы")
            await session.commit()
            return
        if sample.file_id is None:
            self._mark(sample, SAMPLE_STATUS_FAILED, "Файл примерной программы отсутствует")
            await session.commit()
            return
        _, content = await files.read(sample.file_id)
        preview_pdf: bytes | None = None
        if sample.preview_pdf_file_id is not None and sample.preview_pdf_file_id != sample.file_id:
            preview_pdf = (await files.read(sample.preview_pdf_file_id))[1]
        # MarkItDown синхронный — извлечение текста в отдельном потоке.
        text = await asyncio.to_thread(
            extract_text,
            sample.file.original_name if sample.file else "",
            content,
            preview_pdf=preview_pdf,
        )
        prompt = SYSTEM_PROMPT_MODULE if looks_like_module(text) else SYSTEM_PROMPT
        # Флаг проверяется один раз при смене настроек провайдера.
        use_response_format = settings.supports_response_format is True
        program: dict[str, Any] | None = None
        data: SampleContentData | None = None
        skipped_name: str | None = None
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            answer = await ai_client.complete(
                settings.base_url,
                settings.api_key,
                settings.model,
                prompt,
                text,
                response_format_supported=use_response_format,
            )
            try:
                payload = parse_ai_json(answer)
            except ValueError:
                logger.warning("Ответ ИИ без JSON (попытка %s)", attempt, exc_info=True)
                continue
            if payload.get("multiple_programs"):
                self._mark(sample, SAMPLE_STATUS_FAILED, _multiple_programs_message(None))
                await session.commit()
                return
            programs = [
                program
                for program in (_normalize_program(item) for item in payload.get("programs") or [])
                if program is not None
            ]
            if len(programs) > 1:
                self._mark(sample, SAMPLE_STATUS_FAILED, _multiple_programs_message(len(programs)))
                await session.commit()
                return
            if not programs:
                continue
            candidate = programs[0]
            try:
                data = SampleContentData.model_validate(candidate)
            except Exception:
                logger.warning("Программа из ответа ИИ не прошла проверку", exc_info=True)
                skipped_name = str(candidate.get("discipline_name", "?"))
                continue
            program = candidate
            break
        if program is None or data is None:
            message = f"ИИ не нашёл в файле рабочую программу (попыток: {_MAX_ATTEMPTS})"
            if skipped_name is not None:
                message += f": не удалось разобрать «{skipped_name}»"
            self._mark(sample, SAMPLE_STATUS_FAILED, message)
            await session.commit()
            return
        sample.contents.clear()
        await session.flush()
        sample.contents.append(
            SampleProgramContent(
                sample_program_id=sample.id,
                position=0,
                discipline_code=program["discipline_code"],
                discipline_name=program["discipline_name"],
                spec_code=program["spec_code"],
                data=data.model_dump(mode="json"),
            )
        )
        sample.spec_code = program["spec_code"] or None
        # Дисциплина записи — из содержимого файла, а не из рабочей программы.
        sample.discipline_code = program["discipline_code"] or sample.discipline_code
        sample.discipline_name = program["discipline_name"] or sample.discipline_name
        # Издания из примерной сразу попадают в справочник источников:
        # дубликаты не создаются — сверка по ключевым параметрам
        # (название и авторы без регистра, год, если известен).
        publications = PublicationRepository(session)
        for edition in data.editions:
            existing = await publications.find_similar(
                title=edition.title,
                authors=edition.authors or "",
                year=edition.year,
            )
            if existing is not None:
                continue
            await publications.add(
                Publication(
                    kind=edition.kind,
                    title=edition.title,
                    authors=edition.authors or "",
                    title_info=edition.title_info or "",
                    place=edition.place or "",
                    publisher=edition.publisher or "",
                    year=edition.year,
                    pages=edition.pages or "",
                    url=edition.url or "",
                    created_by_id=sample.created_by_id,
                )
            )
        sample.status = SAMPLE_STATUS_READY
        sample.ai_error = None
        await session.commit()

    @staticmethod
    def _mark(sample: SampleProgram, status: str, error: str) -> None:
        sample.status = status
        sample.ai_error = error[:2000]

    async def _fail(
        self,
        session: AsyncSession,
        samples: SampleProgramRepository,
        sample_id: uuid.UUID,
        message: str,
    ) -> None:
        try:
            sample = await samples.get_by_id(sample_id)
            if sample is None:
                return
            self._mark(sample, SAMPLE_STATUS_FAILED, message)
            await session.commit()
        except Exception:
            logger.exception("Не удалось сохранить ошибку обработки ИИ")


async def process_sample(sample_id: uuid.UUID, storage: FileStorage) -> None:
    """Фоновая задача FastAPI: обрабатывает файл в собственной сессии."""
    processor = SampleAiProcessor(async_session_maker)
    await processor.process(sample_id, storage=storage)

# Формат DOCX-шаблона рабочей программы

Основной шаблон: [`work-plan-template.docx`](./work-plan-template.docx).
Минимальный образец формата: [`work-program-template.docx`](./work-program-template.docx).

Это образец шаблона для подстановки значений из БД. Рендеринг реализован в backend:
`app/core/docx_renderer.py` рендерит шаблон по описанному ниже формату, endpoint
`POST /api/v1/work-programs` собирает контекст из БД и сохраняет запись, а файлы
отдаются через `GET /api/v1/work-programs/{id}/docx` и `GET /api/v1/work-programs/{id}/pdf`.
PDF получается конвертацией готового DOCX (`app/services/pdf_converter.py`,
сейчас LibreOffice headless; реализация заменяемая — позже можно подключить OnlyOffice).
Перед сохранением LibreOffice также обновляет содержание и пересохраняет DOCX,
поэтому в скачанном файле уже актуальные номера страниц и нет запроса на
обновление полей при открытии.
Путь к шаблону задаётся настройкой `WORK_PROGRAM_TEMPLATE_PATH`
(в контейнере шаблон лежит в `/app/templates/`).

## Синтаксис плейсхолдеров

| Что пишется в Word | Что означает |
|---|---|
| `{{plan.spec_name}}` | Скалярное значение из объекта `plan` |
| `{{plan.spec_name \| capitalize}}` | Первая буква значения — заглавная, остальные символы не меняются |
| `{{#competencies}} ... {{/competencies}}` | Повторяемый блок: всё между маркерами выводится один раз на каждый элемент массива |
| `{{index}}`, `{{name}}` | Внутри блока — поле текущего элемента массива (префикс не нужен) |
| `{{^last}} ... {{/last}}` | Inverted-секция внутри цикла: содержимое выводится для всех элементов, кроме последнего |
| `{{meta.generated_at}}` | Служебное поле, которое задаёт рендерер |
| `{{#hours.rows}}` в отдельной строке таблицы | Повторяет строки таблицы между маркерами; работает и для вложенных путей |

Правила:

1. Плейсхолдер должен быть **одним фрагментом текста** в Word: не разбивайте
   `{{plan.spec_name}}` курсивом, жирным или разной форматировкой внутри — иначе
   в DOCX он разделится на несколько run и не будет распознан.
2. Если блок дублирует **строку таблицы**, маркеры `{{#...}}` и `{{/...}}` ставятся
   отдельными абзацами до и после таблицы; внутри строки остаются только поля
   (`{{index}}`, `{{code}}`, `{{name}}`). Текстовый цикл можно писать в одном
   абзаце: `... {{#competencies}}{{index}}{{^last}}, {{/last}}{{/competencies}}.`.
   Так же можно перечислить коды в одной ячейке таблицы — без последней запятой.
   Вложенные блоки допустимы, но в этих шаблонах не используются.
3. Неизвестное поле или `null` выводится как `—`.
4. Даты выводятся как `dd.mm.yyyy`; дата со временем — `hh:mm dd.mm.yyyy`.
   Значения из БД с нулевым временем (даты ФГОС, ратификации и т.п.) выводятся
   только как дата (см. `RULES.md`, §5.1).
5. Значения экранируются как XML до вставки в документ.
6. Внутрь `{{field}}` таблицу поместить нельзя — плейсхолдер заменяется текстом.
   А внутрь `{{#...}} … {{/...}}` можно: для таблицы маркеры ставятся отдельными
   абзацами до и после неё, а рендерер дублирует **строку** с плейсхолдерами, не
   всю таблицу. Так сохраняется корректная структура DOCX.
7. Чтобы разделить значения запятой без последней запятой, используйте
   `{{^last}}`: `{{#competencies}}{{index}}{{^last}}, {{/last}}{{/competencies}}`
   даёт `ОК 1, ОК 2`. Поле `last` доступно только внутри `{{#...}}`.
8. Названия компетенций при импорте и ручном сохранении очищаются от любых
   небуквенных символов в конце: точки, запятой, точки с запятой, тире,
   кавычек, цифр и пробелов. Например, `Работать с информацией.;` →
   `Работать с информацией`.
9. Фильтр `capitalize` поднимает регистр только первой буквы значения:
   `{{plan.spec_name|capitalize}}`. Пробелы вокруг `|` допустимы:
   `{{plan.spec_name | capitalize}}`.
10. Для повтора строк таблицы маркеры `{{#name}}` и `{{/name}}` ставятся
    **отдельными строками таблицы**. Рендерер удаляет строки-маркеры и
    копирует строки между ними для каждого элемента массива. Так выводятся
    часы, тематический план и контроль и оценка.

## Поля шаблона и источники данных

### `plan` — учебный план

Источник: `EducationalPlanRead` (`backend/app/schemas/educational_plan.py`), API
`GET /api/v1/educational-plans/{id}`.

| Плейсхолдер | Поле БД / API | Тип |
|---|---|---|
| `{{plan.file_name}}` | `educational_plans.file_name` | `str` |
| `{{plan.group_name}}` | `educational_plans.group_name` | `str \| None` |
| `{{plan.spec_code}}` | `educational_plans.spec_code` | `str` |
| `{{plan.spec_name}}` | `educational_plans.spec_name` | `str` |
| `{{plan.fgos_version}}` | `educational_plans.fgos_version` | `str` |
| `{{plan.document_type}}` | `educational_plans.document_type` | `спо` / `нпо` |
| `{{plan.ed_form}}` | `educational_plans.ed_form` | `очная` / `заочная` |
| `{{plan.year_begin}}` | `educational_plans.year_begin` | `int` |
| `{{plan.fgos_number}}` | `educational_plans.fgos_number` | `str \| None` |
| `{{plan.fgos_date}}` | `educational_plans.fgos_date` | `date \| None` |
| `{{plan.ratif_number}}` | `educational_plans.ratif_number` | `str \| None` |
| `{{plan.ratif_date}}` | `educational_plans.ratif_date` | `date \| None` |
| `{{plan.is_npo}}` | `document_type == "нпо"` | `bool` |
| `{{plan.is_spo}}` | `document_type == "спо"` | `bool` |
| `{{plan.is_profession}}` | `educational_plans.program_kind = "профессия"` | `bool` |
| `{{plan.is_specialty}}` | `educational_plans.program_kind = "специальность"` | `bool` |
| `{{plan.program_type_nominative}}` | `профессия` или `специальность` по `program_kind` | `str` |
| `{{plan.program_type_genitive}}` | `профессии` или `специальности` по `program_kind` | `str` |
| `{{plan.profession_nominative}}` | `профессия` | `str` |
| `{{plan.profession_genitive}}` | `профессии` | `str` |
| `{{plan.specialty_nominative}}` | `специальность` | `str` |
| `{{plan.specialty_genitive}}` | `специальности` | `str` |
| `{{plan.education_level}}` | `НПО` / `СПО` | `str` |
| `{{plan.education_level_nominative}}` | `начальное профессиональное` / `среднее профессиональное` | `str` |
| `{{plan.education_level_genitive}}` | `начального профессионального` / `среднего профессионального` | `str` |

Производные поля (`is_*`, `program_type_*`, `profession_*`, `specialty_*`,
`education_level*`) не хранятся в БД. Уровень образования (`is_spo`/`is_npo`,
`education_level*`) берётся из `document_type`; сейчас разделение СПО/НПО убрано,
поэтому все планы ведутся как СПО (`is_spo = true`, `is_npo = false`).
Вид программы (`is_profession`/`is_specialty`, `program_type_*`) хранится в
`educational_plans.program_kind` и определяется так же, как раньше определялся
тип документа: при импорте по типу РУП из файла (РУП СПО — специальность,
РУП НПО — профессия), при ручном создании — выбором в форме. По коду программы
вид не вычисляется.
`program_type_genitive` нужен для фраз «по профессии/специальности», а
`program_type_nominative` — для заголовков и перечислений.

### `college` — реквизиты образовательной организации

Источник: `GET /api/v1/college` (раздел «Колледж»).

| Плейсхолдер | Поле БД / API | Тип |
|---|---|---|
| `{{college.ministry_name}}` | `college_profile.ministry_name` — министерство | `str \| None` |
| `{{college.organization_name}}` | `college_profile.organization_name` — полное наименование | `str \| None` |
| `{{college.organization_short_name}}` | `college_profile.organization_short_name` — краткое наименование | `str \| None` |

### `discipline`, `department`, `user`, `positions` — одиночные значения

Источники: `GET /api/v1/disciplines?plan_id=…` (дисциплина, для которой собирается
программа), `GET /api/v1/departments`, `GET /api/v1/users/me` /
`GET /api/v1/users`, `GET /api/v1/positions`.

| Плейсхолдер | Поле БД / API | Тип |
|---|---|---|
| `{{discipline.index}}` | `disciplines.index` | `str \| None` |
| `{{discipline.name}}` | `disciplines.name` | `str` |
| `{{discipline.part}}` | тип части дисциплины: `вариативная`, если `variative_hours == total_hours` (max_Var равен o_maxN), иначе `обязательная`; всегда со строчной буквы — для вставки в середину предложения | `str` |
| `{{discipline.part_instrumental}}` | та же часть в творительном падеже: `вариативной` / `обязательной` — для вставки в середину предложения («... является вариативной частью ...») | `str` |
| `{{discipline.is_variative}}` | `variative_hours == total_hours` (дисциплина вариативная) | `bool` |
| `{{department.code}}` | `departments.code` (краткое наименование отделения) | `str` |
| `{{department.name}}` | `departments.name` (полное наименование) | `str` |
| `{{department.head.full_name}}` | заведующий отделением в формате «И.О. Фамилия» (актуальное значение или сохранённый текст подписи) | `str \| None` |
| `{{user.full_name}}` | ФИО составителя в формате «И.О. Фамилия» (`users.doc_name`) | `str \| None` |
| `{{user.cmk.code}}` | `cmks.code` (краткое наименование ЦМК) | `str` |
| `{{user.cmk.name}}` | `cmks.name` (полное наименование) | `str` |
| `{{user.cmk.chair.full_name}}` | председатель ЦМК в формате «И.О. Фамилия» (актуальное значение или сохранённый текст подписи) | `str \| None` |
| `{{positions.<code>.name}}` | `positions.name` для системной должности | `str` |
| `{{positions.<code>.full_name}}` | ФИО пользователя с должностью `<code>` в формате «И.О. Фамилия» | `str \| None` |

В основном шаблоне используются коды должностей `deputy_ur` и `head_umr`.

### `competencies`, `disciplines`, `practices`

Источники: `GET /api/v1/competencies?plan_id=…`, `GET /api/v1/disciplines?plan_id=…`,
`GET /api/v1/practices?plan_id=…`.

При генерации рабочей программы блок `competencies` содержит **компетенции именно
выбранной дисциплины** (связи дисциплин с компетенциями), а не все компетенции плана.

| Блок | Поля внутри | Поле БД / API |
|---|---|---|
| `{{#competencies}}` | `{{index}}` | `competencies.index` |
|  | `{{name}}` | `competencies.name` |
|  | `{{code}}` | `competencies.code` |
|  | `{{#skills}}{{text}}{{/skills}}` | умения из `work_program_competency_rows` (`kind=skill`) |
|  | `{{#knowledge}}{{text}}{{/knowledge}}` | знания из `work_program_competency_rows` (`kind=knowledge`) |
| `{{#disciplines}}` | `{{index}}` | `disciplines.index` |
|  | `{{name}}` | `disciplines.name` |
|  | `{{total_hours}}` | `disciplines.total_hours` |
| `{{#practices}}` | `{{index}}` | `practices.index` |
|  | `{{name}}` | `practices.name` |
|  | `{{total_hours}}` | `practices.total_hours` |

Блок `{{#themes}}` — строки тематического плана с объединением ячеек, как в
редакторе. Текстовые поля: `name`, `content`, `total_hours`, `competencies`.
Дополнительные ключи управляют оформлением (шаблон их не выводит, их применяет
рендерер):

- `merge_columns: 2` — первая ячейка объединяет первые два столбца
  (строки разделов, оставшихся видов работ и «Всего»);
- `vmerge: "restart" | "continue"` — вертикальное объединение первой ячейки
  («Тема N.M Название») и последней (коды компетенций) по всем строкам темы;
- `bold_cells: [индексы]` — ячейки (после объединения столбцов), которые
  выделяются жирным: строки «Содержание», «В том числе практических занятий и
  лабораторных работ», «Самостоятельные работы» внутри темы.

В `name` подставляются «Раздел N» и «Тема N.M», в `content` — «Содержание»,
подписи занятий («Лекционное занятие», «Практическая работа N»…) вместе с их
названиями. Семестры в DOCX не выводятся. `competencies` — коды компетенций
темы (пустой список означает все компетенции дисциплины).

Компетенции в блоке идут в том же порядке, что и в API: естественная сортировка
по `index` (`ОК 2` перед `ОК 10`, `ПК 1.2` перед `ПК 1.10`).

## Текстовый вид шаблона

```text
РАБОЧАЯ ПРОГРАММА УЧЕБНОЙ ДИСЦИПЛИНЫ
{{plan.spec_code}} {{plan.spec_name}}
Группа: {{plan.group_name}}
Год начала обучения: {{plan.year_begin}}

1. Общие сведения
Форма обучения — {{plan.ed_form}}
Версия ФГОС — {{plan.fgos_version}}
Тип документа — {{plan.document_type}}
Программа — {{plan.program_type_nominative | capitalize}}
Министерство — {{college.ministry_name}}
Организация — {{college.organization_name}}
Номер ФГОС — {{plan.fgos_number}}
Дата ФГОС — {{plan.fgos_date}}
Номер ратификации — {{plan.ratif_number}}
Дата ратификации — {{plan.ratif_date}}
Исходный файл плана — {{plan.file_name}}

2. Компетенции
{{#competencies}}
| Индекс | Код | Наименование компетенции |
| {{index}} | {{code}} | {{name}} |
{{/competencies}}

3. Дисциплины
{{#disciplines}}
{{index}} {{name}} — {{total_hours}} ч.
{{/disciplines}}

4. Практики
{{#practices}}
{{index}} {{name}} — {{total_hours}} ч.
{{/practices}}

Сформировано: {{meta.generated_at}}
```

## Данные пошагового редактора

Рабочая программа создаётся как черновик и заполняется по этапам. Данные
хранятся в отдельных таблицах и подставляются в шаблон:

| Блок шаблона | Источник |
|---|---|
| `{{hours.total_max}}`, `{{hours.practice_total}}` | `work_programs.hours` |
| `{{#hours.rows}}{{label}} — {{hours}}{{/hours.rows}}` | строки таблицы часов |
| `{{#themes}}` | `work_program_sections`, `work_program_themes`, `work_program_theme_entries` |
| `{{#material_support}}{{value}}{{/material_support}}` | выбранные аудитории плана: строка на группу, аудитории через запятую |
| `{{#editions}}{{value}}{{/editions}}` | выбранные источники справочника изданий: пронумерованные ссылки по ГОСТ, дата обращения электронных источников — из рабочей программы |
| `{{#assessment_skills_rows}}` | контроль и оценка умений: `result`, `criteria`, `method` |
| `{{#assessment_knowledge_rows}}` | контроль и оценка знаний: `result`, `criteria`, `method` |

Правила проверки перед генерацией:

1. Этап 1 подтверждён, группа заполнена.
2. Часы не превышают объём дисциплины в учебном плане; практическая
   подготовка не больше общего объёма; для курсового проекта указан вид
   аттестации (проект или работа).
3. Тематический план не превышает часы каждого семестра; сумма часов тем и
   оставшихся видов работ (курсовое проектирование, консультации, аттестация)
   должна совпадать с объёмом дисциплины — иначе генерация запрещена.
4. Выбрана хотя бы одна аудитория из учебного плана, выбран хотя бы один источник
   справочника изданий, у электронных источников указана дата обращения
   (она хранится в рабочей программе) и заполнены все три столбца контроля и
   оценки для умений и знаний.

Файлы DOCX/PDF формируются только при отсутствии ошибок и только после
прохождения всех восьми этапов.

## API пошагового редактора

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/api/v1/work-programs` | список; `only_own=true` — только свои |
| `POST` | `/api/v1/work-programs` | создать черновик |
| `GET` | `/api/v1/work-programs/{id}` | все данные этапов и ошибки |
| `PATCH` | `/api/v1/work-programs/{id}` | сохранить данные этапа |
| `POST` | `/api/v1/work-programs/{id}/advance` | перейти к следующему этапу после проверки |
| `GET` | `/api/v1/work-programs/{id}/validation` | проверить перед генерацией |
| `POST` | `/api/v1/work-programs/{id}/generate` | сформировать DOCX и PDF |
| `GET` | `/api/v1/work-programs/{id}/samples` | подходящие примерные программы |
| `POST` | `/api/v1/work-programs/{id}/samples` | загрузить примерную программу и PDF-превью |
| `GET` | `/api/v1/work-programs/available-disciplines` | дисциплины без созданной программы |
| `GET` | `/api/v1/work-programs/settings/practical` | настройки практической подготовки |
| `PUT` | `/api/v1/work-programs/settings/practical` | изменить состав практической подготовки |
| `GET` | `/api/v1/publications` | справочник изданий; `search`, пагинация |
| `POST` | `/api/v1/publications` | добавить источник (этап 7 и страница справочника) |
| `PATCH` | `/api/v1/publications/{id}` | изменить источник: автор записи или админ/менеджер |
| `DELETE` | `/api/v1/publications/{id}` | удалить источник; запрещено, если он используется |

## Что дальше

Формат шаблона менять не придётся: если появятся новые поля, достаточно добавить
их в контекст в `_build_context` сервиса `app/services/work_program.py` и в таблицы
выше — рендерер подставит их автоматически.

Дополнительно:
- готовые файлы называются `РП <группа> <название дисциплины>.docx/.pdf`;
- поле содержания (`TOC`) пересчитывается при генерации (LibreOffice через UNO):
  обновлённый DOCX сохраняется вместе с актуальными номерами страниц и без флага
  `w:updateFields`, поэтому Word не показывает запрос «Обновить поля?» при
  открытии, а PDF сразу содержит правильное содержание;
- поле `meta.generated_at` заполняется моментом генерации.

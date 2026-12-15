# AGENTS.md

Инструкции для AI-агентов, работающих с этим репозиторием. Читается автоматически
из корня проекта. Соблюдение обязательно для любого изменения кода.

> **Обязательно перед началом работы:** прочитайте [RULES.md](./RULES.md) —
> правила модульного разделения файлов, работы с Pydantic, аутентификации,
> Docker и тестов. `RULES.md` дополняет этот файл; при расхождении приоритет у
> `RULES.md`.

---

## 1. Что это за проект

Fullstack-приложение:
- **Backend** — FastAPI (Python 3.12), async, SQLAlchemy 2.0, PostgreSQL, Alembic
- **Frontend** — React 18 + TypeScript + Vite, React Query, React Router, Tailwind
- **Инфраструктура** — Docker Compose, Nginx, GitHub Actions

Назначение: создание и ведение рабочих программ (учебных планов) — основа
приложения: пользователи, роли и права, авторизация, административная панель
управления пользователями.

---

## 2. Быстрый старт

```bash
cp .env.example .env
make up              # docker compose up --build
make migrate         # alembic upgrade head
make seed            # (опционально) демо-данные

# Backend:   http://localhost:8000/docs
# Frontend:  http://localhost:5173
```

## 3. Навигация по коду (codebase-memory)

Для поиска файлов, символов и связей в коде **используйте MCP `codebase-memory`** (через `execute`, namespace `tools["codebase-memory"]`) как основной инструмент навигации. Это снижает слепой перебор файлов и помогает видеть реальные зависимости.

- **Поиск символов/файлов по имени или паттерну:** `search_graph` (при необходимости `search_code` для текста + граф-контекста).
- **Где определён символ / исходник:** `get_code_snippet` (после нахождения через `search_graph`).
- **Связи и влияние изменений:** `trace_path` (callers/callees/data flow), `query_graph` (многоскачковые связи), `detect_changes` (что затронет текущий diff).
- **Общая структура модуля/проекта:** `get_architecture`.
- **Проверка покрытия индекса:** `check_index_coverage` для файла, на который опираетесь.

Когда использовать `grep`/`glob`/`read` вместо codebase-memory:
- точные строковые литералы, конфиги, комментарии, TODO/тексты;
- не-кодовые файлы или случаи, когда нужен буквальный текст;
- проверка фактического содержимого файла перед правкой.

Практика: перед изменением кода сначала найдите точку входа через `codebase-memory`, затем проверьте callers/callees/импорты, и только после этого читайте/правьте конкретные файлы.

## 4. Кодировка

- Во всех файлах проекта и при работе с текстом **всегда используйте UTF-8** (без BOM, если формат не требует иного).
- При чтении/записи файлов в скриптах явно указывайте `encoding="utf-8"` (Python) и UTF-8 для консольного вывода; на Windows не полагайтесь на кодировку по умолчанию (`cp1251`/`charmap`).
- Не меняйте кодировку существующих файлов без необходимости; новые файлы создавайте только в UTF-8.

## 5. Структура репозитория
text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # HTTP-роутеры (тонкие)
│   │   ├── api/v1/router.py    # сборка всех роутеров
│   │   ├── core/               # config, security, logging
│   │   ├── db/                 # session, base, init_db
│   │   ├── models/             # SQLAlchemy-модели
│   │   ├── schemas/            # Pydantic v2
│   │   ├── services/           # бизнес-логика (без HTTP)
│   │   ├── repositories/       # доступ к БД
│   │   └── main.py
│   ├── alembic/                # миграции
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/                # axios-клиент, базовые хуки
│   │   ├── features/           # feature-sliced модули
│   │   ├── entities/           # доменные модели (types + api + ui)
│   │   ├── pages/              # композиция фич в маршруты
│   │   ├── shared/             # ui-kit, lib, config
│   │   └── app/                # провайдеры, роутер
│   ├── public/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── Dockerfile
├── .github/workflows/ci.yml
├── docker-compose.yml
├── Makefile
└── README.md
Правило: никогда не кладите бизнес-логику в api/v1/endpoints/ (backend)
или в pages/ (frontend). Только композиция слоёв.

## 6. Команды
Все команды — через Makefile. Не выдумывайте новые, добавляйте в Makefile.

Команда	Что делает
make up	Поднять всё в Docker
make down	Остановить
make logs	Логи всех сервисов
make migrate	alembic upgrade head
make migration m=...	Создать миграцию: make migration m="add x"
make test	Backend pytest + frontend vitest
make lint	ruff + mypy + eslint + tsc --noEmit
make format	ruff format + prettier
make shell-back	Shell в backend-контейнере
make shell-front	Shell во frontend-контейнере
Перед коммитом обязательно: make format && make lint && make test.

> **Важно про `make test` / `make lint` (backend):** эти команды запускаются
> через `docker compose --profile test run`, который **переиспользует образ
> `backend-test`, не пересобирая его**. Если вы добавили новые backend-файлы
> (тесты, модули), образ может остаться со старой копией кода — линтер и тесты
> молча проверят устаревшую версию, и ошибка проявится только в CI.
> Перед пушем пересобирайте тестовый образ явно:
> ```bash
> docker compose --profile test build backend-test
> ```
> (Инцидент 2026-12-15: новый `tests/test_ai_client.py` не попал в образ,
> локальный линт был зелёным, а CI упал на UP037.)

## 7. Правила backend
7.1. Async everywhere
Все эндпоинты, сервисы, репозитории — async def.

SQLAlchemy: только AsyncSession и create_async_engine.

Запрещено использовать синхронный Session / create_engine.

7.2. Слои
text
endpoint  →  service  →  repository  →  model
   ↑            ↑
 schema       schema
endpoint — валидация через Pydantic, вызов сервиса, маппинг в схему. Никаких запросов в БД.

service — бизнес-логика, транзакции, вызовы нескольких репозиториев.

repository — только запросы к БД, возвращает модели/скаляры.

model — SQLAlchemy, без бизнес-методов.

7.3. Pydantic v2
Все схемы — model_config = ConfigDict(from_attributes=True).

Разделяйте XxxCreate, XxxUpdate (все поля опциональны), XxxRead.

Не отдавайте модели БД напрямую — только через XxxRead.

7.4. Конфиг
Все настройки — через app/core/config.py (pydantic-settings).

Новые переменные обязательно добавляйте в .env.example с комментарием.

Никогда не хардкодьте секреты, URL, пароли в коде.

7.5. Ошибки
Единый формат: {"detail": "..."}.

Бизнес-ошибки — кастомные исключения в app/core/exceptions.py, ловятся глобальным handler'ом.

Не возвращайте 500 для валидации.

7.6. API
Версионирование: /api/v1/.... Новые эндпоинты — через api/v1/router.py.

Каждый роутер — с tags=["domain"] и summary.

Пагинация: skip/limit или cursor. Возвращайте {items, total}.

/health — обязателен.

7.7. Миграции
Любое изменение моделей → Alembic-миграция (make migration m="...").

Миграции должны быть обратимыми (пишите downgrade).

Не редактируйте применённые миграции — создавайте новые.

7.8. Стиль
ruff + mypy --strict. Никаких # type: ignore без комментария-обоснования.

from __future__ import annotations — не нужно (Python 3.12).

Приватные функции — _leading_underscore.

## 8. Правила frontend
8.1. TypeScript strict
strict: true, noUncheckedIndexedAccess: true.

Запрещено any. Используйте unknown + narrowing или дженерики.

Типы API — генерируйте из OpenAPI (pnpm gen:api) или пишите в entities/*/types.ts.

8.2. Данные с сервера — только React Query
Запрещено useEffect + fetch/axios для загрузки данных.

Каждый фича-модуль содержит хуки: useXxxList, useXxx, useCreateXxx, useUpdateXxx, useDeleteXxx.

Инвалидация после мутаций — обязательна.

8.3. HTTP-клиент
Единственный axios-инстанс — src/api/client.ts.

Не создавайте локальные axios.create в компонентах.

Auth-заголовок и обработка 401 — в interceptors.

8.4. Компоненты
Только функциональные + хуки.

Один компонент = один файл = один дефолтный экспорт (для pages) или named (для shared).

Файлы: PascalCase.tsx. Хуки: useSomething.ts. Утилиты: kebab-case.ts.

8.5. Формы
React Hook Form + Zod resolver.

Схема Zod — в entities/<entity>/schema.ts, переиспользуется в форме и в запросе.

8.6. State
Server state — React Query.

URL state — React Router (useSearchParams).

Клиентский глобальный — Zustand (только если реально нужен).

Локальный — useState / useReducer.

8.7. Стили
Tailwind. Кастомные токены — в tailwind.config.ts.

Никаких inline-стилей кроме динамических вычислений.

shadcn/ui — если добавляете компонент, копируйте в shared/ui/, не импортируйте напрямую из пакета.

8.8. Env
Все переменные — VITE_* в frontend/.env.example.

Доступ только через import.meta.env.VITE_*.

Не кладите секреты во фронтенд (они публичны).

## 9. Тесты
Backend
pytest + pytest-asyncio + httpx.AsyncClient.

Фикстура БД — транзакционная с откатом.

Минимум: 1 happy-path тест на каждый endpoint + 1 тест на ключевую бизнес-ошибку.

Тесты — в tests/api/v1/, tests/services/, по домену.

Frontend
vitest + @testing-library/react.

Тестируйте поведение, не реализацию.

Минимум: 1 тест на каждый хук с данными и на ключевой UI-компонент.

Общее
Новый код без тестов не принимается.

Падающие тесты → сначала фикс тестов, потом код.

## 10. Git и коммиты
Conventional Commits: feat:, fix:, refactor:, test:, docs:, chore:.

Один коммит = одно логическое изменение.

В PR-описании: что, зачем, как проверить.

Никогда не коммитьте .env, node_modules/, __pycache__/, dist/, .venv/.

## 11. CI
.github/workflows/ci.yml прогоняет на каждый PR:

make lint

make test

Build Docker-образов; с main — публикация в GitHub Packages (ghcr.io):
ghcr.io/<owner>/work_programm_creator_web/backend и /frontend (PR-сборки не публикуются)

Генерация OpenAPI-типов и проверка, что frontend/src/api/schema.d.ts не изменился

Если CI красный — не мержим, не отключаем проверки.

## 12. Чек-лист перед завершением задачи
Агент обязан пройти чек-лист перед финальным ответом:

□ Код собирается: make up поднимает с нуля.
□ make lint — без ошибок.
□ make test — зелёный.
□ После тестов проект собран для пользователя: docker compose up --build -d.
□ После сборки frontend проверен в браузере (сценарии изменения, консоль без ошибок).
□ После проверки браузер закрыт.
□ Миграция добавлена, если менялись модели.
□ ADR добавлен/обновлён в codebase-memory (manage_adr), если изменение затрагивает архитектурное решение — см. раздел 10 RULES.md.
□ Обновлён .env.example, если появились новые переменные.
□ Обновлён frontend/src/api/schema.d.ts, если менялся backend API.
□ Нет any, console.log, print, TODO в новом коде.
□ Нет секретов в коде и коммитах.
□ README актуален, если менялись команды запуска.
□ CORS настроен для нового origin'а (если нужно).
## 13. Запрещено
❌ Синхронный SQLAlchemy в async-коде.

❌ allow_origins=["*"] в любом env, кроме локального.

❌ any в TypeScript.

❌ useEffect + fetch для данных — только React Query.

❌ Бизнес-логика в роутерах / страницах.

❌ Секреты в репозитории.

❌ God-endpoint (/crud) — только REST по ресурсам.

❌ Правка применённых Alembic-миграций.

❌ Импорт из пакета shadcn/ui минуя shared/ui/.

❌ Отключение тестов, линтеров или CI-шагов.

## 14. Если не уверен
Сначала прочитай существующий код в аналогичном модуле — следуй его паттерну.

Если паттерна нет — предложи решение, опиши trade-offs, спроси подтверждение.

Не изобретай новую структуру/библиотеку, если в проекте уже есть решение.

Любое отклонение от этих правил — с явным комментарием в коде и объяснением в PR.

## 15. Полезные ссылки
Backend OpenAPI: http://localhost:8000/docs

Frontend: http://localhost:5173

CI: .github/workflows/ci.yml

Makefile: корень репозитория

text

---

## Как использовать

1. **Положите `AGENTS.md` в корень репозитория.**
2. Заполните плейсхолдер `<заполнить при создании проекта>` — описание домена.
3. При необходимости добавьте подпроектные файлы:
   - `backend/AGENTS.md` — специфика backend
   - `frontend/AGENTS.md` — специфика frontend
   
   Агенты (Cursor, Codex) читают ближайший `AGENTS.md` по пути файла, поэтому подпроектные файлы **переопределяют** корневой в своей зоне.
4. Ссылку на файл добавьте в `README.md`:
   ```markdown
   > AI-агенты: см. [AGENTS.md](./AGENTS.md).
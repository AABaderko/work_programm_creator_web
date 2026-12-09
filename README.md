# Work Program Creator — основа веб-приложения

FastAPI + fastapi-users + PostgreSQL + React (shadcn/ui). Сейчас реализованы
пользователи (ФИО, должность, ЦМК), справочники должностей, отделений и ЦМК,
роли/права, авторизация и панель управления пользователями, а также генерация
рабочих программ из DOCX-шаблона ([docs/templates/README.md](./docs/templates/README.md))
с сохранением записей и скачиванием в DOCX/PDF.

> AI-агенты: см. [AGENTS.md](./AGENTS.md) и [RULES.md](./RULES.md).

## Состав

| Компонент | Технологии | Порт |
|-----------|------------|------|
| Backend | FastAPI, fastapi-users, SQLAlchemy 2.0 (async), Alembic | 8000 |
| Database | PostgreSQL 17 (docker compose, named volume) | 5432 |
| Frontend | React 18, TypeScript, Vite, React Query, Tailwind, shadcn/ui | 5173 |

## Быстрый старт

```bash
cp .env.example .env
make up
```

Если `make` недоступен (Windows):

```powershell
docker compose up --build -d
docker compose logs -f
```

После старта:

- Frontend: http://localhost:5173
- Backend (Swagger): http://localhost:8000/docs
- Health-check: http://localhost:8000/health

Демо-администратор создаётся автоматически из `.env`:
**логин `admin`, пароль `admin12345`** (измените `ADMIN_*` в `.env` для своей среды).

## Команды

| Команда | Назначение |
|---------|------------|
| `make up` / `make down` | Поднять / остановить сервисы |
| `make logs` | Логи всех сервисов |
| `make migrate` | Применить миграции Alembic (также выполняется в entrypoint) |
| `make migration m="add x"` | Новая миграция |
| `make seed` | Повторно применить сиды ролей и администратора |
| `make test` | pytest + vitest (backend-тесты идут в тестовом образе, `make up` не требуется) |
| `make lint` | ruff + mypy + eslint + tsc |
| `make format` | ruff format + prettier |
| `make build` | Собрать образы (docker compose build) |
| `make shell-back` | Shell в backend-контейнере |
| `make install` | Установить frontend-зависимости (`npm install`) |

Дополнительно во frontend (`cd frontend`):

| Команда | Назначение |
|---------|------------|
| `npm run gen:api` | Сгенерировать `src/api/schema.d.ts` из OpenAPI запущенного backend |
| `npm run build` | Production-сборка (tsc + vite) |

На Windows без `make` используйте `docker compose ...` напрямую, а для
frontend-команд — `cd frontend && npm run lint` и т.д.

## CI

`.github/workflows/ci.yml` на каждый PR и push в `main`:

1. Job `backend` (параллельно): `ruff check`, `ruff format --check`, `mypy`, `pytest`
   (PostgreSQL поднимается как service-контейнер, зависимости ставит `uv` из `uv.lock`).
2. Job `backend`: миграции, запуск backend, проверка `/health`,
   генерация OpenAPI-типов (`npm run gen:api`) и проверка, что `src/api/schema.d.ts` не изменился.
3. Job `frontend` (параллельно): `eslint`, `tsc --noEmit`, `vitest`, production-сборка.
4. Job `images` (после backend и frontend): сборка Docker-образов с кэшем GitHub Actions
   (`docker-compose.ci.yml`) и smoke-тест: `/health` backend и страница frontend.

## Структура

```
backend/
  app/
    api/v1/endpoints/   # тонкие HTTP-роутеры
    api/deps.py         # зависимости: текущий пользователь, права, сервисы
    core/               # config, security (JWT), permissions, exceptions, directories
    db/                 # base, session, init_db (сиды), seed.py
    models/             # SQLAlchemy-модели (user, role, position, department, cmk)
    schemas/            # Pydantic v2-схемы (пользователь, справочники, пагинация)
    repositories/       # только запросы к БД
    services/           # бизнес-логика + интеграция с fastapi-users
    main.py
  alembic/versions/     # миграции (0001_initial, 0002_user_structure)
  tests/                # pytest: auth, users, directories
frontend/
  src/
    api/                # axios-клиент, токен, ошибки, query-keys
    app/                # провайдеры, роутер, layout, стили
    entities/           # user, role, session, position, department, cmk: типы + api + хуки + UI
    features/           # auth, users: формы, диалоги, таблица
    pages/              # login, users, not-found
    shared/             # ui-kit (shadcn/ui), lib, config
```

## API

| Метод | Путь | Право | Описание |
|-------|------|-------|----------|
| POST | `/api/v1/auth/jwt/login` | — | Вход по логину и паролю (form-data) |
| POST | `/api/v1/auth/jwt/logout` | токен | Выход |
| GET | `/api/v1/users/me` | токен | Текущий пользователь |
| PATCH | `/api/v1/users/me` | токен | Смена своего email/пароля |
| GET | `/api/v1/users` | `users:read` | Список (поиск по логину/email/ФИО, роль, skip/limit) |
| POST | `/api/v1/users` | `users:create` | Создание |
| GET | `/api/v1/users/{id}` | `users:read` | Получение |
| PATCH | `/api/v1/users/{id}` | `users:update` | Обновление |
| DELETE | `/api/v1/users/{id}` | `users:delete` | Удаление |
| GET | `/api/v1/positions` | `directories:read` | Должности |
| POST/PATCH/DELETE | `/api/v1/positions[/{id}]` | `directories:manage` | Управление должностями |
| GET | `/api/v1/departments` | `directories:read` | Отделения |
| POST/PATCH/DELETE | `/api/v1/departments[/{id}]` | `directories:manage` | Управление отделениями |
| GET | `/api/v1/cmks` | `directories:read` | ЦМК |
| POST/PATCH/DELETE | `/api/v1/cmks[/{id}]` | `directories:manage` | Управление ЦМК |
| GET | `/api/v1/roles` | `roles:read` | Роли с правами |
| GET | `/api/v1/permissions` | `roles:read` | Справочник прав |

Роли создаются при старте: `admin` (все права), `manager` (просмотр),
`user` (базовый доступ). Изменить набор прав можно в `app/core/permissions.py`.
Должности, отделения и ЦМК засеиваются при старте; системные должности нельзя
удалить, преподаватель обязан состоять в ЦМК.

## Проверка перед коммитом

```bash
make format && make lint && make test
```

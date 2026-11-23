# PROJECT.md — Work Program Creator

Веб-приложение для создания и ведения рабочих программ (учебных планов).

**Текущий этап: основа приложения.** Реализованы пользователи, роли и права,
JWT-авторизация и административная панель управления пользователями. Доменные
сущности рабочих программ — следующий этап (примеры планов лежат в `example/`).

---

## Стек

| Слой | Технологии |
|------|------------|
| Backend | Python 3.12, FastAPI, fastapi-users, SQLAlchemy 2.0 (async), Alembic, Pydantic v2 |
| База данных | PostgreSQL 17 (поднимается через docker compose) |
| Frontend | React 18, TypeScript (strict), Vite, Tailwind CSS, shadcn/ui |
| Данные на фронтенде | React Query, React Router, React Hook Form + Zod, axios |
| Инфраструктура | Docker Compose, Nginx (раздача сборки + прокси `/api`), GitHub Actions |
| Качество | ruff + mypy (strict), pytest; eslint + tsc, vitest + Testing Library |

## Реализовано

### Модель данных

- **Пользователь** (`users`): `login`, `password` (хранится как `hashed_password`,
  argon2/bcrypt через fastapi-users), `email`, `role_id`, флаги `is_active`,
  `is_superuser`, `is_verified`, timestamps. Логин и email уникальны.
- **Роль** (`roles`): `code`, `name`, `description`, `permissions` (JSONB),
  `is_system`. Системные роли создаются при старте идемпотентно.

### Роли и права

| Роль | Права |
|------|-------|
| `admin` (Администратор) | все права |
| `manager` (Менеджер) | `users:read`, `roles:read` |
| `user` (Пользователь) | `roles:read` |

Права: `users:read`, `users:create`, `users:update`, `users:delete`, `roles:read`.
Состав прав задаётся в `backend/app/core/permissions.py`. Суперпользователь
(`is_superuser`) определяется ролью `admin` и имеет все права.

### Авторизация

- JWT (Bearer) через fastapi-users; вход **по логину**, не по email
  (переопределён `UserManager.authenticate`).
- Время жизни токена и секрет — из окружения (`ACCESS_TOKEN_LIFETIME_SECONDS`,
  `SECRET_KEY`).
- Первый администратор создаётся при старте из `ADMIN_LOGIN` / `ADMIN_EMAIL` /
  `ADMIN_PASSWORD`.

### API (`/api/v1`)

| Метод | Путь | Доступ | Назначение |
|-------|------|--------|------------|
| POST | `/auth/jwt/login` | — | Вход (form-data: username=логин, password) |
| POST | `/auth/jwt/logout` | токен | Выход |
| GET | `/users/me` | токен | Текущий пользователь |
| PATCH | `/users/me` | токен | Смена своих email/пароля |
| GET | `/users` | `users:read` | Список: поиск, фильтр по роли, skip/limit |
| POST | `/users` | `users:create` | Создание пользователя |
| GET | `/users/{id}` | `users:read` | Получение пользователя |
| PATCH | `/users/{id}` | `users:update` | Обновление (включая роль и пароль) |
| DELETE | `/users/{id}` | `users:delete` | Удаление (нельзя удалить себя) |
| GET | `/roles` | `roles:read` | Справочник ролей |
| GET | `/permissions` | `roles:read` | Справочник прав |
| GET | `/health` | — | Проверка доступности |

Бизнес-правила: уникальность логина/email, запрет выдачи `is_superuser` напрямую,
синхронизация флага с ролью `admin`, запрет удаления последнего администратора
и собственной учётной записи. Ошибки — единый формат `{"detail": "..."}`.

### Frontend

- Страница входа (`/login`) и защищённая панель пользователей (`/users`).
- Таблица пользователей: поиск по логину/email, фильтр по роли, пагинация.
- Диалоги создания и редактирования (логин, email, пароль, роль, активность),
  удаление с подтверждением.
- Кнопки управления показываются только при наличии соответствующих прав.
- shadcn/ui компоненты скопированы в `src/shared/ui/`; серверные данные — только
  через React Query; формы — React Hook Form + Zod.

### Инфраструктура и качество

- `docker-compose.yml`: `db` (PostgreSQL 17, healthcheck, named volume),
  `backend` (миграции при старте + uvicorn), `frontend` (Nginx).
- Миграции Alembic (асинхронный env, обратимые).
- Тесты: backend — 10 (pytest + httpx, SQLite in-memory с откатом),
  frontend — 7 (vitest + Testing Library).
- CI (`.github/workflows/ci.yml`): линтеры и тесты обоих слоёв, миграции,
  генерация OpenAPI-типов (`npm run gen:api` → `src/api/schema.d.ts`) с проверкой
  неизменности, production-сборка и сборка Docker-образов.

## Структура

```
backend/
  app/
    api/v1/endpoints/   # тонкие HTTP-роутеры (auth, users, roles, health)
    api/deps.py         # зависимости: текущий пользователь, права, сервисы
    core/               # config, security (JWT), permissions, exceptions
    db/                 # base, session, init_db (сиды), seed
    models/             # SQLAlchemy: User, Role
    schemas/            # Pydantic v2: Create/Update/Read
    repositories/       # только запросы к БД
    services/           # бизнес-логика + UserManager fastapi-users
    main.py
  alembic/versions/     # миграции
  tests/                # pytest: auth, users
frontend/
  src/
    api/                # axios-клиент, токен, ошибки, query-keys, schema.d.ts
    app/                # провайдеры, роутер, layout, стили
    entities/           # user, role, session: типы + api + хуки + UI
    features/           # auth, users: формы, диалоги, таблица
    pages/              # login, users, not-found
    shared/             # ui-kit (shadcn/ui), lib, config
example/                # примеры учебных планов (.osf/.onf) для будущего домена
```

## Запуск

```bash
cp .env.example .env
docker compose up --build -d   # или make up
```

- Frontend: http://localhost:5173
- Backend (Swagger): http://localhost:8000/docs
- Демо-администратор: **admin / admin12345** (меняется через `ADMIN_*` в `.env`)

Все команды — через [Makefile](./Makefile); подробнее — в [README.md](./README.md).

## Правила разработки

- [AGENTS.md](./AGENTS.md) — инструкции для AI-агентов и чек-лист задачи.
- [RULES.md](./RULES.md) — модульное разделение, Pydantic, аутентификация,
  Docker, тесты (приоритет над AGENTS.md при расхождении).

## Дальнейшие шаги (план)

1. Домен рабочих программ: сущности учебного плана, дисциплин, семестров
   (ориентир — форматы `.osf`/`.onf` из `example/`).
2. Импорт/экспорт учебных планов.
3. Расширение ролей и прав под домен рабочих программ.
4. Управление ролями через UI (сейчас справочник только читается).

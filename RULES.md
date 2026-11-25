# RULES.md — правила разработки

Обязательные правила для людей и AI-агентов. Дополняют [AGENTS.md](./AGENTS.md);
при расхождении приоритет у `RULES.md`.

---

## 1. Принцип модульности (главное правило)

Код **обязательно** разделяется на модули по назначению. Один файл — одна
ответственность. Запрещено складывать транспорт, бизнес-логику, доступ к данным
и типы в один файл.

### Backend (FastAPI)

```
endpoint  →  service  →  repository  →  model
     ↑           ↑
   schema     schema
```

| Слой | Где лежит | Что можно | Что нельзя |
|------|-----------|-----------|------------|
| Endpoint | `app/api/v1/endpoints/` | HTTP-параметры, валидация, проверка прав, вызов сервиса | SQL-запросы, бизнес-логика |
| Service | `app/services/` | бизнес-правила, транзакции, вызов нескольких репозиториев | HTTP-объекты (`Request`, `HTTPException` — только доменные исключения) |
| Repository | `app/repositories/` | запросы к БД через `AsyncSession` | бизнес-правила, хеширование паролей |
| Model | `app/models/` | описание таблиц и связей | бизнес-методы |
| Schema | `app/schemas/` | Pydantic-модели запросов/ответов | работу с БД |
| Core | `app/core/` | конфиг, безопасность, права, исключения | доменную логику |

Правила:

1. Один класс/группа тесно связанных классов на файл: `user.py`, `role.py`.
2. Все имена файлов — `snake_case`, пакеты собираются в `__init__.py`.
3. Импорт «вниз» по слоям (`endpoint → service → repository → model`),
   обратные импорты запрещены. Общие типы — в `core` или `schemas`.
4. Эндпоинты тонкие: максимум валидация + вызов сервиса + маппинг в схему.
5. Каждый домен (users, roles, auth) имеет свой роутер, сервис и репозиторий.

### Frontend (React, feature-sliced)

```
app  →  pages  →  features  →  entities  →  shared
```

| Слой | Где лежит | Что можно |
|------|-----------|-----------|
| app | `src/app/` | провайдеры, роутер, глобальные стили |
| pages | `src/pages/` | композиция фич и layout'ов, маршрут |
| features | `src/features/` | пользовательские действия (формы, диалоги, кнопки) |
| entities | `src/entities/` | типы, api-функции, хуки данных, отображение сущности |
| shared | `src/shared/` | ui-kit, утилиты, конфиг |

Правила:

1. Бизнес-логика и запросы к API не живут в `pages/` и в UI-компонентах.
2. Компонент = один файл; `PascalCase.tsx` — компоненты, `useSomething.ts` — хуки,
   `kebab-case.ts` — утилиты. Экспорт компонентов — named (кроме страниц).
3. Серверные данные — только через React Query. `useEffect + fetch/axios`
   для загрузки данных запрещён.
4. HTTP-клиент один — `src/api/client.ts`. Локальные `axios.create` запрещены.
5. Типы API — в `entities/<entity>/types.ts` (snake_case, как в OpenAPI) или
   генерируются из OpenAPI.
6. UI-примитивы (shadcn/ui) копируются в `shared/ui/` и не импортируются
   из пакетов напрямую.

---

## 2. Модели данных только через Pydantic

1. Для каждой модели данных (сущности API) обязателен набор Pydantic v2-схем в
   `backend/app/schemas/`:
   - `XxxCreate` — создание;
   - `XxxUpdate` — частичное обновление (все поля опциональны);
   - `XxxRead` — ответ API;
   - при необходимости `XxxListResponse` (`{items, total}`).
2. Базовые классы — `BaseUserCreate`, `BaseUserUpdate`, `BaseUser` из
   `fastapi-users` (пользователь управляется `fastapi-users`), но публичные
   схемы всегда определяются в проекте и не отдаются наружу напрямую из БД.
3. Все схемы: `model_config = ConfigDict(from_attributes=True)`.
4. Модель БД никогда не возвращается из эндпоинта — только `XxxRead`.
5. Даты — `datetime` (ISO 8601), идентификаторы — `UUID4`, e-mail — `EmailStr`.
6. Валидация входа — в схеме (`Field(min_length=...)`, `pattern=...`), а не в
   эндпоинте.
7. Для фронтенда TypeScript-типы повторяют схемы API (`snake_case`).

---

## 3. Аутентификация и права

1. Аутентификация — `fastapi-users` + JWT (`BearerTransport` + `JWTStrategy`).
2. Логин выполняется по полю `login`, а не по e-mail (переопределён
   `UserManager.authenticate`).
3. Пароли хранятся только в виде хеша (`pwdlib[argon2]`), в API не возвращаются.
4. Права описываются перечислением `Permission` (`core/permissions.py`) и
   хранятся у роли. Проверка — зависимость `require_permission(...)`.
5. Каждый защищённый эндпоинт явно указывает требуемое право.
6. Роли `admin`, `manager`, `user` создаются при старте приложения (идемпотентно).
7. Администратор создаётся из переменных окружения при первом запуске.
8. Нельзя удалить или деактивировать самого себя.

---

## 4. Backend: общие правила

1. Только async: `AsyncSession`, `create_async_engine`, `async def`.
   Синхронный SQLAlchemy запрещён.
2. Настройки — только через `app/core/config.py` (`pydantic-settings`).
   Новые переменные добавляются в `.env.example` с комментарием.
3. Ошибки API — единый формат `{"detail": "..."}`. Бизнес-ошибки — доменные
   исключения из `app/core/exceptions.py`.
4. Версионирование: `/api/v1/...`, сборка роутеров — `app/api/v1/router.py`.
5. Пагинация: `skip`/`limit`, ответ `{items, total}`.
6. Любое изменение моделей → Alembic-миграция с рабочим `downgrade`.
   Применённые миграции не редактируются.
7. Секреты, URL и пароли не хардкодятся.
8. `ruff` + `mypy --strict`; `# type: ignore` — только с комментарием.

---

## 5. Frontend: общие правила

1. TypeScript `strict: true`, `noUncheckedIndexedAccess: true`, `any` запрещён.
2. Формы — React Hook Form + Zod; схема — рядом с сущностью.
3. Серверное состояние — React Query, инвалидация после мутаций обязательна.
4. URL-состояние — React Router (`useSearchParams`); локальное — `useState`.
5. Стили — Tailwind, токены — в `tailwind.config.ts`. Inline-стили только для
   динамических вычислений (например, ширины прогресса).
6. Все переменные окружения — `VITE_*`; секретов во фронтенде нет.
7. Доступ к защищённым страницам — только через `ProtectedRoute`.
8. Кнопки управления показываются с учётом прав текущего пользователя.

### 5.1. Форматы дат в интерфейсе

1. Дата без времени — `dd.mm.yyyy`, например `25.11.2026`.
2. Дата со временем — `hh:mm dd.mm.yyyy`, например `03:32 25.11.2026`.
3. Пустое значение отображается как `—`.
4. Форматировать только через `frontend/src/shared/lib/date.ts`
   (`formatDate` и `formatDateTime`); API передаёт ISO 8601.

---

## 6. Docker и окружение

1. Вся инфраструктура поднимается `docker compose up` из корня.
2. Сервисы: `db` (PostgreSQL), `backend` (FastAPI), `frontend` (Nginx + React).
3. Backend ждёт готовности БД (`healthcheck`), миграции применяются в entrypoint.
4. Данные PostgreSQL — в named volume.
5. Образы не содержат `.env`; переменные передаются через `environment`/`env_file`.
6. Порты по умолчанию: backend `8000`, frontend `5173`, db `5432`.

---

## 7. Тесты

1. Backend: `pytest` + `pytest-asyncio` + `httpx.AsyncClient`, БД — SQLite
   in-memory с теми же моделями.
2. Минимум на каждый эндпоинт — happy-path + тест ошибки доступа/валидации.
3. Frontend: `vitest` + `@testing-library/react`; тестируется поведение.
4. Новый код без тестов не принимается. CI красный — не мержим.

---

## 8. Git

1. Conventional Commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`.
2. Один коммит — одно логическое изменение.
3. `.env`, `node_modules/`, `dist/`, `__pycache__/`, `.venv/` не коммитятся.

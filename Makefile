# Все команды проекта. Windows-пользователям без make: см. README.md.

.PHONY: help up down restart logs ps migrate migration seed test test-back test-front \
	lint lint-back lint-front format shell-back shell-front install clean

help:
	@echo "make up            - поднять все сервисы (docker compose up --build)"
	@echo "make down          - остановить сервисы"
	@echo "make logs          - логи всех сервисов"
	@echo "make migrate       - применить миграции Alembic"
	@echo "make migration m=  - создать миграцию (make migration m=\"add x\")"
	@echo "make seed          - засеять роли и администратора"
	@echo "make test          - backend + frontend тесты"
	@echo "make lint          - ruff + mypy + eslint + tsc"
	@echo "make format        - ruff format + prettier"
	@echo "make shell-back    - shell в backend-контейнере"
	@echo "make shell-front   - shell в frontend-контейнере"

up:
	docker compose up --build -d

down:
	docker compose down

restart: down up

logs:
	docker compose logs -f

ps:
	docker compose ps

migrate:
	docker compose exec backend alembic upgrade head

migration:
	docker compose exec backend alembic revision --autogenerate -m "$(m)"

seed:
	docker compose exec backend python -m app.db.seed

test: test-back test-front

test-back:
	docker compose exec backend pytest

test-front:
	cd frontend && npm run test -- --run

lint: lint-back lint-front

lint-back:
	docker compose exec backend ruff check .
	docker compose exec backend mypy app

lint-front:
	cd frontend && npm run lint
	cd frontend && npm run typecheck

format:
	docker compose exec backend ruff format .
	cd frontend && npm run format

shell-back:
	docker compose exec backend sh

shell-front:
	docker compose exec frontend sh

install:
	cd frontend && npm install

clean:
	docker compose down -v
	rm -rf frontend/node_modules frontend/dist

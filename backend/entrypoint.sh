#!/bin/sh
set -e

if [ "$#" -eq 0 ]; then
    echo "Applying database migrations..."
    alembic upgrade head

    echo "Starting API..."
    # BACKEND_WORKERS задаётся в .env / docker compose (см. .env.example).
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers \
        --workers "${BACKEND_WORKERS:-2}"
fi

# Позволяет запускать произвольные команды в контейнере, например:
# docker compose --profile test run --rm backend-test pytest -q
exec "$@"

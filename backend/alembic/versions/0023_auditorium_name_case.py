"""перенормировка наименований групп и аудиторий (первая буква заглавная).
Revision ID: 0023_auditorium_name_case
Revises: 0022_plan_auditoriums
Create Date: 2026-12-07
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from app.core.auditorium_text import normalize_auditorium_name

revision: str = "0023_auditorium_name_case"
down_revision: str | None = "0022_plan_auditoriums"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Привести уже сохранённые наименования к единому формату.

    Без этого повторный импорт плана создаст дубликаты: нормализованные
    названия из файла перестанут совпадать со строками в верхнем регистре.
    """
    connection = op.get_bind()
    for table in ("auditorium_groups", "auditoriums"):
        rows = connection.execute(sa.text(f"SELECT id, name FROM {table}")).fetchall()
        for row_id, name in rows:
            normalized = normalize_auditorium_name(name)[0]
            if normalized and normalized != name:
                connection.execute(
                    sa.text(f"UPDATE {table} SET name = :name WHERE id = :id"),
                    {"name": normalized, "id": str(row_id)},
                )


def downgrade() -> None:
    """Восстановить исходный регистр названий нельзя.

    Информация о нём не сохраняется, записи остаются в новом формате.
    """
    # Операция необратима по данным.

"""убирание хвостовых символов в названиях групп и аудиторий.
Revision ID: 0024_auditorium_name_eol
Revises: 0023_auditorium_name_case
Create Date: 2026-12-07
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from app.core.auditorium_text import normalize_auditorium_name

revision: str = "0024_auditorium_name_eol"
down_revision: str | None = "0023_auditorium_name_case"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Названия должны заканчиваться на букву или цифру: убираем хвостовые символы.

    Обновляются только записи, у которых нормализованное название
    отличается от сохранённого.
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
    """Восстановить убранные хвостовые символы нельзя — они не хранятся."""

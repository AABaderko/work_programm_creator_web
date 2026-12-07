"""Убрать завершающие небуквенные символы из названий компетенций.

Например, «Работать с информацией.;» → «Работать с информацией».
Если после очистки не остаётся букв, исходное значение сохраняется.

Revision ID: 0014_clean_competency_names
Revises: 0013_plan_program_kind
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014_clean_competency_names"
down_revision: str | None = "0013_plan_program_kind"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _normalize(name: str) -> str:
    value = name.strip()
    end = len(value)
    while end > 0 and not value[end - 1].isalpha():
        end -= 1
    return value[:end]


def upgrade() -> None:
    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id, name FROM competencies")).mappings().all()
    for row in rows:
        cleaned = _normalize(row["name"])
        if cleaned and cleaned != row["name"]:
            connection.execute(
                sa.text("UPDATE competencies SET name = :name WHERE id = :id"),
                {"name": cleaned, "id": row["id"]},
            )


def downgrade() -> None:
    # Удалённые знаки не сохранялись, поэтому откат оставляет очищенные названия.
    pass

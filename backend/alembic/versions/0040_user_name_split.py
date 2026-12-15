"""Разделение ФИО пользователя на фамилию, имя и отчество.

Revision ID: 0040
Revises: 0039
Create Date: 2026-12-14

Поле `users.full_name` заменяется тремя полями: `last_name`, `first_name`,
`patronymic` (имя и отчество необязательны). Существующие значения разбираются:
первое слово — фамилия, второе — имя, остальные — отчество.

Форматы записей вычисляются в коде (`app.core.person_name`):
- полное — «Фамилия Имя Отчество»;
- краткое для интерфейса — «Фамилия И.О.»;
- для рабочей программы — «И.О. Фамилия».
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0040_user_name_split"
down_revision: str | None = "0039_document_templates"
branch_labels = None
depends_on = None


def _split_parts() -> list[tuple[str, str | None, str | None, str | None]]:
    """Разобрать сохранённые ФИО на (id, фамилия, имя, отчество)."""
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id, full_name FROM users")).fetchall()
    parts: list[tuple[str, str | None, str | None, str | None]] = []
    for row in rows:
        user_id, full = row[0], row[1]
        chunks = (full or "").split()
        last = chunks[0] if chunks else (full or "")
        first = chunks[1] if len(chunks) > 1 else None
        patronymic = " ".join(chunks[2:]) if len(chunks) > 2 else None
        parts.append((user_id, last, first, patronymic))
    return parts


def upgrade() -> None:
    op.add_column("users", sa.Column("last_name", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("first_name", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("patronymic", sa.String(length=100), nullable=True))

    for user_id, last, first, patronymic in _split_parts():
        op.execute(
            sa.text(
                "UPDATE users SET last_name = :last, first_name = :first, "
                "patronymic = :patronymic WHERE id = :user_id"
            ).bindparams(user_id=user_id, last=last, first=first, patronymic=patronymic)
        )

    op.alter_column("users", "last_name", existing_type=sa.String(length=100), nullable=False)
    op.drop_column("users", "full_name")


def downgrade() -> None:
    op.add_column("users", sa.Column("full_name", sa.String(length=200), nullable=True))
    op.execute("UPDATE users SET full_name = concat_ws(' ', last_name, first_name, patronymic)")
    op.alter_column("users", "full_name", existing_type=sa.String(length=200), nullable=False)
    op.drop_column("users", "first_name")
    op.drop_column("users", "patronymic")
    op.drop_column("users", "last_name")

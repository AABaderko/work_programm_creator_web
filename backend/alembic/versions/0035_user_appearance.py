"""Личные настройки внешнего вида пользователя: палитра и режим темы."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0035_user_appearance"
down_revision: str | None = "0034_work_program_responsible"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_appearance",
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        # NULL — используется тема сайта по умолчанию (site_appearance.theme).
        sa.Column("theme", sa.String(32), nullable=True),
        sa.Column("mode", sa.String(16), nullable=False, server_default="system"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("user_appearance")

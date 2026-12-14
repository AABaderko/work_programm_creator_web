"""Категория источника рабочей программы: основной или дополнительный."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0036_edition_category"
down_revision: str | None = "0035_user_appearance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "work_program_editions",
        sa.Column("category", sa.String(16), nullable=False, server_default="main"),
    )


def downgrade() -> None:
    op.drop_column("work_program_editions", "category")

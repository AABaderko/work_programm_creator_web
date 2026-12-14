"""Ответственные лица рабочей программы как сохранённый текст."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0034_work_program_responsible"
down_revision: str | None = "0033_feedback"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "work_programs",
        sa.Column("responsible", JSONB(), nullable=False, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("work_programs", "responsible")

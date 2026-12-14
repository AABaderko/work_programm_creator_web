"""Часы вариативной части дисциплины (max_Var)."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0037_discipline_variative_hours"
down_revision: str | None = "0036_edition_category"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("disciplines", sa.Column("variative_hours", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("disciplines", "variative_hours")

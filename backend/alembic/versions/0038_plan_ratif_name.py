"""Кем одобрен учебный план: поле ratif_name из Ratif/@WhoRatif."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0038_plan_ratif_name"
down_revision: str | None = "0037_discipline_variative_hours"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "educational_plans",
        sa.Column("ratif_name", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("educational_plans", "ratif_name")

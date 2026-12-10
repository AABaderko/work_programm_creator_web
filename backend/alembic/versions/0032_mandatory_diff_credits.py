"""Переключатель «Обязательные дифференцированные зачеты» для учебных планов."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0032_mandatory_diff_credits"
down_revision: str | None = "0031_logo_backdrop"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "educational_plans",
        sa.Column(
            "mandatory_diff_credits",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    op.drop_column("educational_plans", "mandatory_diff_credits")

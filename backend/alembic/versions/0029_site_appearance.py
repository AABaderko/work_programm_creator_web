"""Настройки внешнего вида сайта: палитра и логотип."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0029_site_appearance"
down_revision: str | None = "0028_sample_ai"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "site_appearance",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("theme", sa.String(32), nullable=False, server_default="default"),
        sa.Column(
            "logo_file_id",
            sa.Uuid(),
            sa.ForeignKey("stored_files.id"),
            nullable=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("site_appearance")

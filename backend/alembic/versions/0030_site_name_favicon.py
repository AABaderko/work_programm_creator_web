"""Название сайта и favicon для настроек внешнего вида."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0030_site_name_favicon"
down_revision: str | None = "0029_site_appearance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "site_appearance",
        sa.Column(
            "site_name",
            sa.String(100),
            nullable=False,
            server_default="Work Program Creator",
        ),
    )
    op.add_column(
        "site_appearance",
        sa.Column("favicon_file_id", sa.Uuid(), sa.ForeignKey("stored_files.id"), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("site_appearance", "favicon_file_id")
    op.drop_column("site_appearance", "site_name")

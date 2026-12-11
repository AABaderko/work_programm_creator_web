"""Подложка логотипа в настройках внешнего вида."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0031_logo_backdrop"
down_revision: str | None = "0030_site_name_favicon"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "site_appearance",
        sa.Column("logo_backdrop", sa.Boolean(), nullable=False, server_default=sa.true()),
    )


def downgrade() -> None:
    op.drop_column("site_appearance", "logo_backdrop")

"""Глобальные настройки практической подготовки.

Revision ID: 0017_practical_settings
Revises: 0016_work_program_editor
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017_practical_settings"
down_revision: str | None = "0016_work_program_editor"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "work_program_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("practical_components", sa.JSON(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("work_program_settings")

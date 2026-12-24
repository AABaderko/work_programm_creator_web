"""Блокированные занятия аттестации КТП (диф. зачет / зачет).

Revision ID: 0044_calendar_plan_attestation
Revises: 0043_calendar_plan_title
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0044_calendar_plan_attestation"
down_revision: str | None = "0043_calendar_plan_title"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "calendar_plan_lessons",
        sa.Column("is_locked", sa.Boolean(), nullable=False, server_default="false"),
    )


def downgrade() -> None:
    op.drop_column("calendar_plan_lessons", "is_locked")

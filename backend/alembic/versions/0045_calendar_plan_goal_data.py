"""Данные шаблона цели занятия КТП (goal_data).

Revision ID: 0045_calendar_plan_goal_data
Revises: 0044_calendar_plan_attestation
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON

revision: str = "0045_calendar_plan_goal_data"
down_revision: str | None = "0044_calendar_plan_attestation"
branch_labels = None
depends_on = None

json_type = JSON().with_variant(JSONB(), "postgresql")


def upgrade() -> None:
    op.add_column("calendar_plan_lessons", sa.Column("goal_data", json_type, nullable=True))


def downgrade() -> None:
    op.drop_column("calendar_plan_lessons", "goal_data")

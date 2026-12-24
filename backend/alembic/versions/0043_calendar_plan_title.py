"""Титульные данные КТП: связь с РП и переопределения пользователем.

Revision ID: 0043_calendar_plan_title
Revises: 0042_calendar_plans
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0043_calendar_plan_title"
down_revision: str | None = "0042_calendar_plans"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "calendar_plans", sa.Column("specialty_code", sa.String(length=50), nullable=True)
    )
    op.add_column(
        "calendar_plans", sa.Column("specialty_name", sa.String(length=500), nullable=True)
    )
    op.add_column(
        "calendar_plans", sa.Column("discipline_code", sa.String(length=50), nullable=True)
    )
    op.add_column(
        "calendar_plans", sa.Column("cmk_chair_name", sa.String(length=255), nullable=True)
    )
    op.add_column(
        "calendar_plans",
        sa.Column("teacher_overridden", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "calendar_plans",
        sa.Column("deputy_overridden", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "calendar_plans",
        sa.Column("cmk_overridden", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.drop_column("calendar_plans", "director_name")
    op.drop_column("calendar_plans", "department_head_name")

    op.add_column("calendar_plan_lessons", sa.Column("semester", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("calendar_plan_lessons", "semester")
    op.add_column(
        "calendar_plans", sa.Column("department_head_name", sa.String(length=255), nullable=True)
    )
    op.add_column(
        "calendar_plans", sa.Column("director_name", sa.String(length=255), nullable=True)
    )
    op.drop_column("calendar_plans", "cmk_overridden")
    op.drop_column("calendar_plans", "deputy_overridden")
    op.drop_column("calendar_plans", "teacher_overridden")
    op.drop_column("calendar_plans", "cmk_chair_name")
    op.drop_column("calendar_plans", "discipline_code")
    op.drop_column("calendar_plans", "specialty_name")
    op.drop_column("calendar_plans", "specialty_code")

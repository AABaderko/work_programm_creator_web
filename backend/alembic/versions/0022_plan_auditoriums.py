"""группы и аудитории учебного плана (тэг Auditoriums).
Revision ID: 0022_plan_auditoriums
Revises: 0021_theme_competency_codes
Create Date: 2026-12-07
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0022_plan_auditoriums"
down_revision: str | None = "0021_theme_competency_codes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "auditorium_groups",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("educational_plans.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_auditorium_groups_plan_id", "auditorium_groups", ["plan_id"])
    op.create_table(
        "auditoriums",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("educational_plans.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "group_id",
            sa.Uuid(),
            sa.ForeignKey("auditorium_groups.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("num_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_auditoriums_plan_id", "auditoriums", ["plan_id"])
    op.create_index("ix_auditoriums_group_id", "auditoriums", ["group_id"])


def downgrade() -> None:
    op.drop_index("ix_auditoriums_group_id", table_name="auditoriums")
    op.drop_index("ix_auditoriums_plan_id", table_name="auditoriums")
    op.drop_table("auditoriums")
    op.drop_index("ix_auditorium_groups_plan_id", table_name="auditorium_groups")
    op.drop_table("auditorium_groups")

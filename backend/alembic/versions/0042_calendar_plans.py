"""Календарно-тематические планы (КТП).

Revision ID: 0042
Revises: 0041
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0042_calendar_plans"
down_revision: str | None = "0041_ai_response_format"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "calendar_plan_settings",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("lesson_kinds", sa.JSON(), nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    op.create_table(
        "calendar_plans",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "work_program_id",
            sa.Uuid(),
            sa.ForeignKey("work_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("course", sa.Integer(), nullable=False),
        sa.Column("semesters", sa.JSON(), nullable=False),
        sa.Column("discipline_name", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("specialty_title", sa.String(length=500), nullable=True),
        sa.Column("group_name", sa.String(length=100), nullable=True),
        sa.Column("academic_year", sa.String(length=20), nullable=True),
        sa.Column("director_name", sa.String(length=255), nullable=True),
        sa.Column("deputy_director_name", sa.String(length=255), nullable=True),
        sa.Column("teacher_name", sa.String(length=255), nullable=True),
        sa.Column("department_head_name", sa.String(length=255), nullable=True),
        sa.Column(
            "docx_file_id",
            sa.Uuid(),
            sa.ForeignKey("stored_files.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "pdf_file_id",
            sa.Uuid(),
            sa.ForeignKey("stored_files.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_by_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint(
            "work_program_id", "course", name="uq_calendar_plans_work_program_course"
        ),
    )
    op.create_index("ix_calendar_plans_work_program_id", "calendar_plans", ["work_program_id"])
    op.create_index("ix_calendar_plans_created_by_id", "calendar_plans", ["created_by_id"])

    op.create_table(
        "calendar_plan_lessons",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("calendar_plans.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lesson_number", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("theme_title", sa.String(length=1000), nullable=False),
        sa.Column("hours", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lesson_type", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("lesson_kind", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("goal", sa.Text(), nullable=True),
        sa.Column("homework", sa.Text(), nullable=True),
        sa.Column("source_theme_id", sa.Uuid(), nullable=True),
        sa.Column("source_entry_id", sa.Uuid(), nullable=True),
        sa.Column("work_number", sa.Integer(), nullable=True),
    )
    op.create_index("ix_calendar_plan_lessons_plan_id", "calendar_plan_lessons", ["plan_id"])


def downgrade() -> None:
    op.drop_index("ix_calendar_plan_lessons_plan_id", table_name="calendar_plan_lessons")
    op.drop_table("calendar_plan_lessons")
    op.drop_index("ix_calendar_plans_created_by_id", table_name="calendar_plans")
    op.drop_index("ix_calendar_plans_work_program_id", table_name="calendar_plans")
    op.drop_table("calendar_plans")
    op.drop_table("calendar_plan_settings")

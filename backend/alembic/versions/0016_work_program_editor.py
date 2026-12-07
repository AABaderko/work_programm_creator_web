"""Пошаговый редактор рабочих программ и примерные программы.

Revision ID: 0016_work_program_editor
Revises: 0015_college_profile
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016_work_program_editor"
down_revision: str | None = "0015_college_profile"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sample_programs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("discipline_code", sa.String(length=50), nullable=True),
        sa.Column("discipline_name", sa.String(length=500), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=True),
        sa.Column("preview_pdf_file_id", sa.Uuid(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["file_id"],
            ["stored_files.id"],
            name="fk_sample_programs_file_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["preview_pdf_file_id"],
            ["stored_files.id"],
            name="fk_sample_programs_preview_pdf_file_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name="fk_sample_programs_created_by_id",
            ondelete="SET NULL",
        ),
    )
    op.create_index("ix_sample_programs_discipline_code", "sample_programs", ["discipline_code"])
    op.create_index("ix_sample_programs_discipline_name", "sample_programs", ["discipline_name"])

    op.add_column(
        "work_programs",
        sa.Column("current_step", sa.Integer(), server_default="1", nullable=False),
    )
    op.add_column(
        "work_programs",
        sa.Column("is_completed", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "work_programs",
        sa.Column("verified", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column("work_programs", sa.Column("sample_program_id", sa.Uuid(), nullable=True))
    op.add_column(
        "work_programs",
        sa.Column("hours", sa.JSON(), server_default=sa.text("'{}'"), nullable=False),
    )
    op.add_column(
        "work_programs",
        sa.Column("material_support", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
    )
    op.add_column(
        "work_programs",
        sa.Column("editions", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
    )
    op.add_column(
        "work_programs",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_foreign_key(
        "fk_work_programs_sample_program_id",
        "work_programs",
        "sample_programs",
        ["sample_program_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "work_program_competency_rows",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("work_program_id", sa.Uuid(), nullable=False),
        sa.Column("competency_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["work_program_id"],
            ["work_programs.id"],
            name="fk_wp_competency_rows_work_program_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["competency_id"],
            ["competencies.id"],
            name="fk_wp_competency_rows_competency_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "ix_wp_competency_rows_work_program_id",
        "work_program_competency_rows",
        ["work_program_id"],
    )
    op.create_index(
        "ix_wp_competency_rows_competency_id",
        "work_program_competency_rows",
        ["competency_id"],
    )

    op.create_table(
        "work_program_themes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("work_program_id", sa.Uuid(), nullable=False),
        sa.Column("semester", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("total_hours", sa.Integer(), nullable=False),
        sa.Column("theory_hours", sa.Integer(), nullable=False),
        sa.Column("practice_hours", sa.Integer(), nullable=False),
        sa.Column("self_study_hours", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["work_program_id"],
            ["work_programs.id"],
            name="fk_wp_themes_work_program_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_wp_themes_work_program_id", "work_program_themes", ["work_program_id"])

    op.create_table(
        "work_program_assessment_rows",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("work_program_id", sa.Uuid(), nullable=False),
        sa.Column("section", sa.String(length=20), nullable=False),
        sa.Column("column", sa.String(length=20), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["work_program_id"],
            ["work_programs.id"],
            name="fk_wp_assessment_rows_work_program_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "ix_wp_assessment_rows_work_program_id",
        "work_program_assessment_rows",
        ["work_program_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_wp_assessment_rows_work_program_id",
        table_name="work_program_assessment_rows",
    )
    op.drop_table("work_program_assessment_rows")
    op.drop_index("ix_wp_themes_work_program_id", table_name="work_program_themes")
    op.drop_table("work_program_themes")
    op.drop_index(
        "ix_wp_competency_rows_competency_id",
        table_name="work_program_competency_rows",
    )
    op.drop_index(
        "ix_wp_competency_rows_work_program_id",
        table_name="work_program_competency_rows",
    )
    op.drop_table("work_program_competency_rows")
    op.drop_constraint("fk_work_programs_sample_program_id", "work_programs", type_="foreignkey")
    op.drop_column("work_programs", "updated_at")
    op.drop_column("work_programs", "editions")
    op.drop_column("work_programs", "material_support")
    op.drop_column("work_programs", "hours")
    op.drop_column("work_programs", "sample_program_id")
    op.drop_column("work_programs", "verified")
    op.drop_column("work_programs", "is_completed")
    op.drop_column("work_programs", "current_step")
    op.drop_index("ix_sample_programs_discipline_name", table_name="sample_programs")
    op.drop_index("ix_sample_programs_discipline_code", table_name="sample_programs")
    op.drop_table("sample_programs")

"""Таблица созданных рабочих программ и ссылки на сгенерированные файлы.

Revision ID: 0011_work_programs
Revises: 0010_stored_files
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_work_programs"
down_revision: str | None = "0010_stored_files"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "work_programs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("discipline_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("year_begin", sa.Integer(), nullable=False),
        sa.Column("group_name", sa.String(length=100), nullable=True),
        sa.Column("docx_file_id", sa.Uuid(), nullable=True),
        sa.Column("pdf_file_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"],
            ["educational_plans.id"],
            name="fk_work_programs_plan_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["discipline_id"],
            ["disciplines.id"],
            name="fk_work_programs_discipline_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name="fk_work_programs_created_by_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["docx_file_id"],
            ["stored_files.id"],
            name="fk_work_programs_docx_file_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["pdf_file_id"],
            ["stored_files.id"],
            name="fk_work_programs_pdf_file_id",
            ondelete="SET NULL",
        ),
    )
    op.create_index("ix_work_programs_plan_id", "work_programs", ["plan_id"], unique=False)
    op.create_index(
        "ix_work_programs_discipline_id", "work_programs", ["discipline_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_work_programs_discipline_id", table_name="work_programs")
    op.drop_index("ix_work_programs_plan_id", table_name="work_programs")
    op.drop_table("work_programs")

"""Разделы и записи тематического плана.

Revision ID: 0020_thematic_sections
Revises: 0019_remove_fos_order_fields
Create Date: 2026-12-07
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020_thematic_sections"
down_revision: str | None = "0019_remove_fos_order_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "work_program_sections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("work_program_id", sa.Uuid(), nullable=False),
        sa.Column("semester", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(
            ["work_program_id"],
            ["work_programs.id"],
            name="fk_wp_sections_work_program_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_wp_sections_work_program_id", "work_program_sections", ["work_program_id"])

    op.add_column("work_program_themes", sa.Column("section_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_wp_themes_section_id",
        "work_program_themes",
        "work_program_sections",
        ["section_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_wp_themes_section_id", "work_program_themes", ["section_id"])

    op.create_table(
        "work_program_theme_entries",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("theme_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=True),
        sa.Column("hours", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(
            ["theme_id"],
            ["work_program_themes.id"],
            name="fk_wp_theme_entries_theme_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_wp_theme_entries_theme_id", "work_program_theme_entries", ["theme_id"])

    # Переносим существующие темы: по разделу на каждый семестр рабочей программы.
    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT work_program_id, semester, MIN(position) AS first_position "
            "FROM work_program_themes GROUP BY work_program_id, semester "
            "ORDER BY work_program_id, semester"
        )
    ).all()
    sections: dict[tuple[uuid.UUID, int], uuid.UUID] = {}
    position_by_program: dict[uuid.UUID, int] = {}
    for work_program_id, semester, _ in rows:
        position = position_by_program.get(work_program_id, 0)
        position_by_program[work_program_id] = position + 1
        section_id = uuid.uuid4()
        sections[(work_program_id, int(semester))] = section_id
        connection.execute(
            sa.text(
                "INSERT INTO work_program_sections "
                "(id, work_program_id, semester, title, position) "
                "VALUES (:id, :work_program_id, :semester, :title, :position)"
            ),
            {
                "id": section_id,
                "work_program_id": work_program_id,
                "semester": semester,
                "title": "",
                "position": position,
            },
        )
    for (work_program_id, semester), section_id in sections.items():
        connection.execute(
            sa.text(
                "UPDATE work_program_themes SET section_id = :section_id "
                "WHERE work_program_id = :work_program_id AND semester = :semester"
            ),
            {
                "section_id": section_id,
                "work_program_id": work_program_id,
                "semester": semester,
            },
        )
    op.alter_column("work_program_themes", "section_id", nullable=False)


def downgrade() -> None:
    op.drop_index("ix_wp_theme_entries_theme_id", table_name="work_program_theme_entries")
    op.drop_table("work_program_theme_entries")
    op.drop_index("ix_wp_themes_section_id", table_name="work_program_themes")
    op.drop_constraint("fk_wp_themes_section_id", "work_program_themes", type_="foreignkey")
    op.drop_column("work_program_themes", "section_id")
    op.drop_index("ix_wp_sections_work_program_id", table_name="work_program_sections")
    op.drop_table("work_program_sections")

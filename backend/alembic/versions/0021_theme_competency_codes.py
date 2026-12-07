"""коды компетенций тем и перенос строк «Содержание» в часы тем.

Revision ID: 0021_theme_competency_codes
Revises: 0020_thematic_sections
Create Date: 2026-12-07
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0021_theme_competency_codes"
down_revision: str | None = "0020_thematic_sections"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "work_program_themes",
        sa.Column("competency_codes", JSONB(), nullable=False, server_default="[]"),
    )

    # У тем больше нет отдельной записи «Содержание»: её часы уходят
    # в total_hours темы, а текст сохраняется в content.
    connection = op.get_bind()
    connection.execute(
        sa.text(
            "UPDATE work_program_themes AS t "
            "SET total_hours = t.total_hours + COALESCE(s.entry_hours, 0) "
            "FROM (SELECT theme_id, SUM(hours) AS entry_hours "
            "      FROM work_program_theme_entries WHERE kind = 'content' "
            "      GROUP BY theme_id) AS s "
            "WHERE s.theme_id = t.id"
        )
    )
    connection.execute(
        sa.text(
            "UPDATE work_program_themes AS t "
            "SET content = s.title "
            "FROM (SELECT DISTINCT ON (theme_id) theme_id, title "
            "      FROM work_program_theme_entries "
            "      WHERE kind = 'content' AND title IS NOT NULL "
            "      ORDER BY theme_id, position) AS s "
            "WHERE s.theme_id = t.id AND t.content IS NULL"
        )
    )
    connection.execute(sa.text("DELETE FROM work_program_theme_entries WHERE kind = 'content'"))


def downgrade() -> None:
    # Обратный перенос записей «Содержание» невозможен без потери
    # исходного деления часов — столбец компетенций убираем как есть.
    op.drop_column("work_program_themes", "competency_codes")

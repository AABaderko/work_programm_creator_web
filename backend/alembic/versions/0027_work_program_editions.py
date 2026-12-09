"""дата обращения источника задаётся в рабочей программе.

Общая дата обращения из справочника изданий убрана: она хранится в
связях `work_program_editions` и своя у каждой программы.
"""

from __future__ import annotations

import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0027_work_program_editions"
down_revision: str | None = "0026_publications"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_column("publications", "access_date")
    op.create_table(
        "work_program_editions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "work_program_id",
            sa.Uuid(),
            sa.ForeignKey("work_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "publication_id",
            sa.Uuid(),
            sa.ForeignKey("publications.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("access_date", sa.Date(), nullable=True),
    )

    bind = op.get_bind()
    programs = bind.execute(sa.text("SELECT id, edition_ids FROM work_programs")).fetchall()
    for program_id, edition_ids in programs:
        for position, value in enumerate(edition_ids or []):
            bind.execute(
                sa.text(
                    "INSERT INTO work_program_editions "
                    "(id, work_program_id, publication_id, position, access_date) "
                    "VALUES (gen_random_uuid(), :program_id, :publication_id, :position, NULL)"
                ),
                {"program_id": program_id, "publication_id": value, "position": position},
            )
    op.drop_column("work_programs", "edition_ids")


def downgrade() -> None:
    op.add_column(
        "work_programs",
        sa.Column("edition_ids", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
    )
    bind = op.get_bind()
    rows = bind.execute(
        sa.text(
            "SELECT work_program_id, publication_id FROM work_program_editions "
            "ORDER BY work_program_id, position"
        )
    ).fetchall()
    grouped: dict[str, list[str]] = {}
    for program_id, publication_id in rows:
        grouped.setdefault(program_id, []).append(publication_id)
    for program_id, publication_ids in grouped.items():
        bind.execute(
            sa.text("UPDATE work_programs SET edition_ids = CAST(:ids AS json) WHERE id = :id"),
            {"ids": json.dumps(publication_ids), "id": program_id},
        )
    op.drop_table("work_program_editions")
    op.add_column("publications", sa.Column("access_date", sa.Date(), nullable=True))

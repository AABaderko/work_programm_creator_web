"""справочник изданий по ГОСТ Р 7.0.100-2018.

Этап 7 рабочей программы теперь выбирает источники из справочника
`publications`. Свободный список `editions` конвертируется: каждая
строка становится записью справочника, программы получают `edition_ids`.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0026_publications"
down_revision: str | None = "0025_work_program_auditoriums"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "publications",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("language", sa.String(10), nullable=False, server_default="ru"),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("authors", sa.Text(), nullable=False, server_default=""),
        sa.Column("title_info", sa.Text(), nullable=False, server_default=""),
        sa.Column("responsibility", sa.Text(), nullable=False, server_default=""),
        sa.Column("edition_info", sa.Text(), nullable=False, server_default=""),
        sa.Column("place", sa.Text(), nullable=False, server_default=""),
        sa.Column("publisher", sa.Text(), nullable=False, server_default=""),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("pages", sa.Text(), nullable=False, server_default=""),
        sa.Column("physical_info", sa.Text(), nullable=False, server_default=""),
        sa.Column("series", sa.Text(), nullable=False, server_default=""),
        sa.Column("series_issn", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("isbn", sa.Text(), nullable=False, server_default=""),
        sa.Column("container_title", sa.Text(), nullable=False, server_default=""),
        sa.Column("issue", sa.Text(), nullable=False, server_default=""),
        sa.Column("url", sa.Text(), nullable=False, server_default=""),
        sa.Column("access_date", sa.Date(), nullable=True),
        sa.Column(
            "created_by_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.add_column(
        "work_programs",
        sa.Column("edition_ids", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
    )

    bind = op.get_bind()
    programs = bind.execute(
        sa.text("SELECT id, created_by_id, editions FROM work_programs")
    ).fetchall()
    for program_id, user_id, editions in programs:
        publication_ids: list[str] = []
        for value in editions or []:
            text = str(value or "").strip()
            if not text:
                continue
            publication_id = str(uuid.uuid4())
            bind.execute(
                sa.text(
                    "INSERT INTO publications (id, kind, language, title, created_by_id) "
                    "VALUES (:id, 'book', 'ru', :title, :user_id)"
                ),
                {"id": publication_id, "title": text[:500], "user_id": user_id},
            )
            publication_ids.append(publication_id)
        bind.execute(
            sa.text("UPDATE work_programs SET edition_ids = CAST(:ids AS json) WHERE id = :id"),
            {"ids": json.dumps(publication_ids), "id": program_id},
        )

    op.drop_column("work_programs", "editions")


def downgrade() -> None:
    op.add_column(
        "work_programs",
        sa.Column("editions", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
    )
    op.drop_column("work_programs", "edition_ids")
    op.drop_table("publications")

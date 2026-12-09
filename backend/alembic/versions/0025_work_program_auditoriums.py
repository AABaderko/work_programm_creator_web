"""выбранные аудитории учебного плана в рабочей программе.

Материально-техническое обеспечение теперь формируется из аудиторий
учебного плана, поэтому свободный текст `material_support` заменён
списком идентификаторов `auditorium_ids`.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0025_work_program_auditoriums"
down_revision: str | None = "0024_auditorium_name_eol"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "work_programs",
        sa.Column("auditorium_ids", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
    )
    op.drop_column("work_programs", "material_support")


def downgrade() -> None:
    op.add_column(
        "work_programs",
        sa.Column("material_support", sa.JSON(), server_default=sa.text("'[]'"), nullable=False),
    )
    op.drop_column("work_programs", "auditorium_ids")

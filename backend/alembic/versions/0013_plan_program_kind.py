"""Добавить вид программы учебного плана: профессия или специальность.

Вид программы определяется по типу документа из файла (РУП СПО / РУП НПО)
и хранится в плане. Уровень образования при этом всегда СПО.
Для уже загруженных планов исходный тип файла не сохранялся, поэтому
профессии восстанавливаем по расширению `.onf`, остальные считаем
специальностями.

Revision ID: 0013_plan_program_kind
Revises: 0012_document_type_spo
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013_plan_program_kind"
down_revision: str | None = "0012_document_type_spo"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "educational_plans",
        sa.Column(
            "program_kind",
            sa.String(length=20),
            nullable=False,
            server_default="специальность",
        ),
    )
    op.execute(
        "UPDATE educational_plans SET program_kind = 'профессия' "
        "WHERE lower(file_name) LIKE '%.onf'"
    )


def downgrade() -> None:
    op.drop_column("educational_plans", "program_kind")

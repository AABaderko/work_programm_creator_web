"""Свести тип документа учебных планов к СПО.

Разделение СПО/НПО в приложении убрано: поле `document_type` остаётся для
совместимости, но все планы ведутся как СПО. Ранее загруженные планы с НПО
переводятся в СПО.

Revision ID: 0012_document_type_spo
Revises: 0011_work_programs
Create Date: 2026-12-02
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0012_document_type_spo"
down_revision: str | None = "0011_work_programs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("UPDATE educational_plans SET document_type = 'спо' WHERE document_type <> 'спо'")


def downgrade() -> None:
    # Исходные значения НПО не сохранялись, поэтому откат оставляет СПО.
    pass

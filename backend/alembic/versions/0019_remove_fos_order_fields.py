"""remove fos order fields from educational plans

Revision ID: 0019_remove_fos_order_fields
Revises: 0018_fos_order_fields
Create Date: 2026-12-06 00:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0019_remove_fos_order_fields"
down_revision = "0018_fos_order_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("educational_plans", "fos_order_date")
    op.drop_column("educational_plans", "fos_order_number")


def downgrade() -> None:
    op.add_column(
        "educational_plans",
        sa.Column("fos_order_number", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "educational_plans",
        sa.Column("fos_order_date", sa.DateTime(timezone=True), nullable=True),
    )

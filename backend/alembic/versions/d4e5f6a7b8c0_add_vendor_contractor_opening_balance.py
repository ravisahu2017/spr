"""Add opening_balance, opening_balance_date, and opening_balance_notes to vendor_contractors.

Revision ID: d4e5f6a7b8c0
Revises: c3d4e5f6a7b9
Create Date: 2026-12-26 12:40:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c0"
down_revision: Union[str, None] = "c3d4e5f6a7b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "vendor_contractors",
        sa.Column("opening_balance", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "vendor_contractors",
        sa.Column("opening_balance_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "vendor_contractors",
        sa.Column("opening_balance_notes", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("vendor_contractors", "opening_balance_notes")
    op.drop_column("vendor_contractors", "opening_balance_date")
    op.drop_column("vendor_contractors", "opening_balance")

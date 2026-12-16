"""create faq_items table for role-aware help and faq center

Revision ID: d7a3f19c5e21
Revises: c2d4e8a91b03
Create Date: 2026-12-16 07:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d7a3f19c5e21"
down_revision: Union[str, None] = "c2d4e8a91b03"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "faq_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("question", sa.String(length=255), nullable=False),
        sa.Column("answer_summary", sa.Text(), nullable=False),
        sa.Column("steps", sa.JSON(), nullable=False),
        sa.Column("module", sa.String(length=32), nullable=False),
        sa.Column("target_roles", sa.JSON(), nullable=False),
        sa.Column("action_label", sa.String(length=80), nullable=True),
        sa.Column("action_route", sa.String(length=120), nullable=True),
        sa.Column("keywords", sa.String(length=255), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("question"),
    )
    op.create_index(op.f("ix_faq_items_module"), "faq_items", ["module"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_faq_items_module"), table_name="faq_items")
    op.drop_table("faq_items")

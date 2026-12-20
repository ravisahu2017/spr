"""create purchase_order_items table and backfill existing single-item POs

Revision ID: b2c3d4e5f6a8
Revises: a1b2c3d4e5f7
Create Date: 2026-12-20 21:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a8"
down_revision: Union[str, None] = "a1b2c3d4e5f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "purchase_order_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("purchase_order_id", sa.Integer(), nullable=False),
        sa.Column("material_id", sa.Integer(), nullable=False),
        sa.Column("ordered_quantity", sa.Float(), nullable=False),
        sa.Column("unit_rate", sa.Float(), server_default="0", nullable=False),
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
        sa.ForeignKeyConstraint(
            ["purchase_order_id"],
            ["purchase_orders.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["material_id"],
            ["materials.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "purchase_order_id",
            "material_id",
            name="uq_po_items_po_material",
        ),
    )
    op.create_index(
        "ix_purchase_order_items_purchase_order_id",
        "purchase_order_items",
        ["purchase_order_id"],
    )
    op.create_index(
        "ix_purchase_order_items_material_id",
        "purchase_order_items",
        ["material_id"],
    )

    op.execute(
        """
        INSERT INTO purchase_order_items (
            purchase_order_id,
            material_id,
            ordered_quantity,
            unit_rate,
            created_at,
            updated_at
        )
        SELECT
            id,
            material_id,
            ordered_quantity,
            unit_rate,
            created_at,
            updated_at
        FROM purchase_orders
        """
    )


def downgrade() -> None:
    op.drop_index(
        "ix_purchase_order_items_material_id",
        table_name="purchase_order_items",
    )
    op.drop_index(
        "ix_purchase_order_items_purchase_order_id",
        table_name="purchase_order_items",
    )
    op.drop_table("purchase_order_items")

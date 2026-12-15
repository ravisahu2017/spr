"""create units table for sprint 2 unit inventory matrix

Revision ID: c2d4e8a91b03
Revises: 8e794d6d64eb
Create Date: 2026-12-15 23:15:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c2d4e8a91b03"
down_revision: Union[str, None] = "8e794d6d64eb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "units",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("floor_id", sa.Integer(), nullable=False),
        sa.Column("unit_number", sa.String(length=40), nullable=False),
        sa.Column("unit_type", sa.String(length=24), nullable=False),
        sa.Column("carpet_area_sqft", sa.Float(), nullable=False),
        sa.Column("super_built_up_area_sqft", sa.Float(), nullable=False),
        sa.Column("facing", sa.String(length=40), nullable=True),
        sa.Column("rate_per_sqft", sa.Float(), nullable=False),
        sa.Column("plc_amount", sa.Float(), nullable=False),
        sa.Column("parking_charges", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("hold_prospect_name", sa.String(length=150), nullable=True),
        sa.Column("hold_prospect_phone", sa.String(length=20), nullable=True),
        sa.Column("hold_notes", sa.Text(), nullable=True),
        sa.Column("hold_placed_by_user_id", sa.Integer(), nullable=True),
        sa.Column("hold_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hold_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("booked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sold_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("buyer_name_ref", sa.String(length=150), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["floor_id"], ["building_floors.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["hold_placed_by_user_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id", "unit_number", name="uq_units_project_unit_number"
        ),
    )
    op.create_index(op.f("ix_units_floor_id"), "units", ["floor_id"], unique=False)
    op.create_index(
        op.f("ix_units_hold_expires_at"), "units", ["hold_expires_at"], unique=False
    )
    op.create_index(
        op.f("ix_units_project_id"), "units", ["project_id"], unique=False
    )
    op.create_index(op.f("ix_units_status"), "units", ["status"], unique=False)
    op.create_index(
        op.f("ix_units_unit_type"), "units", ["unit_type"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_units_unit_type"), table_name="units")
    op.drop_index(op.f("ix_units_status"), table_name="units")
    op.drop_index(op.f("ix_units_project_id"), table_name="units")
    op.drop_index(op.f("ix_units_hold_expires_at"), table_name="units")
    op.drop_index(op.f("ix_units_floor_id"), table_name="units")
    op.drop_table("units")

"""create notification_rules and notification_logs tables

Revision ID: f1a2b3c4d5e6
Revises: e9a1b2c3d4e5
Create Date: 2026-12-17 09:55:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, None] = "e9a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "notification_rules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_key", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("audience", sa.String(length=32), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("default_mode", sa.String(length=40), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("is_financial", sa.Boolean(), nullable=False),
        sa.Column("whatsapp_template_name", sa.String(length=100), nullable=True),
        sa.Column("sms_dlt_template_id", sa.String(length=64), nullable=True),
        sa.Column("message_template", sa.Text(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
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
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_key"),
    )
    op.create_index(
        op.f("ix_notification_rules_category"),
        "notification_rules",
        ["category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notification_rules_event_key"),
        "notification_rules",
        ["event_key"],
        unique=True,
    )

    op.create_table(
        "notification_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("event_key", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("channel_mode", sa.String(length=40), nullable=False),
        sa.Column("recipient_name", sa.String(length=150), nullable=False),
        sa.Column("recipient_phone", sa.String(length=24), nullable=False),
        sa.Column("recipient_role", sa.String(length=40), nullable=True),
        sa.Column("message_text", sa.Text(), nullable=False),
        sa.Column("whatsapp_url", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("provider_name", sa.String(length=64), nullable=False),
        sa.Column("provider_message_id", sa.String(length=120), nullable=True),
        sa.Column("fallback_used", sa.Boolean(), nullable=False),
        sa.Column("fallback_reason", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.String(length=500), nullable=True),
        sa.Column("reference_type", sa.String(length=40), nullable=True),
        sa.Column("reference_id", sa.Integer(), nullable=True),
        sa.Column("is_financial", sa.Boolean(), nullable=False),
        sa.Column("triggered_by_user_id", sa.Integer(), nullable=True),
        sa.Column("resent_from_log_id", sa.Integer(), nullable=True),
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
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["triggered_by_user_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_notification_logs_category"),
        "notification_logs",
        ["category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notification_logs_channel_mode"),
        "notification_logs",
        ["channel_mode"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notification_logs_event_key"),
        "notification_logs",
        ["event_key"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notification_logs_is_financial"),
        "notification_logs",
        ["is_financial"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notification_logs_project_id"),
        "notification_logs",
        ["project_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notification_logs_recipient_phone"),
        "notification_logs",
        ["recipient_phone"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notification_logs_status"),
        "notification_logs",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_notification_logs_status"), table_name="notification_logs")
    op.drop_index(
        op.f("ix_notification_logs_recipient_phone"), table_name="notification_logs"
    )
    op.drop_index(
        op.f("ix_notification_logs_project_id"), table_name="notification_logs"
    )
    op.drop_index(
        op.f("ix_notification_logs_is_financial"), table_name="notification_logs"
    )
    op.drop_index(
        op.f("ix_notification_logs_event_key"), table_name="notification_logs"
    )
    op.drop_index(
        op.f("ix_notification_logs_channel_mode"), table_name="notification_logs"
    )
    op.drop_index(
        op.f("ix_notification_logs_category"), table_name="notification_logs"
    )
    op.drop_table("notification_logs")
    op.drop_index(
        op.f("ix_notification_rules_event_key"), table_name="notification_rules"
    )
    op.drop_index(
        op.f("ix_notification_rules_category"), table_name="notification_rules"
    )
    op.drop_table("notification_rules")

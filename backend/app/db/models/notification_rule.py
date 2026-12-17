from enum import Enum
from sqlalchemy import JSON, Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class NotificationChannelMode(str, Enum):
    """Supported 3-mode notification delivery channels across SPR Infra Homes ERP."""

    SPR_WHATSAPP_WITH_SMS_FALLBACK = "spr_whatsapp_with_sms_fallback"
    USER_WHATSAPP = "user_whatsapp"
    SMS = "sms"


class NotificationCategory(str, Enum):
    """Module category grouping for notification rules and audit logs."""

    STAFF = "staff"
    CONSTRUCTION = "construction"
    INVENTORY = "inventory"
    CONTRACTORS = "contractors"
    VENDORS = "vendors"
    UNIT_SALES = "unit_sales"
    COLLECTIONS = "collections"
    DOCUMENTS = "documents"


class NotificationAudience(str, Enum):
    """Primary recipient group for a notification event rule."""

    INTERNAL_TEAM = "internal_team"
    BUYER = "buyer"
    VENDOR = "vendor"
    CONTRACTOR = "contractor"
    MIXED = "mixed"


class NotificationRule(TimestampMixin, Base):
    """Owner-configurable per-event notification channel rule and message template."""

    __tablename__ = "notification_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_key: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    audience: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    default_mode: Mapped[str] = mapped_column(String(40), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_financial: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    default_recipient_roles: Mapped[list[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    whatsapp_template_name: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    sms_dlt_template_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    message_template: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=100, nullable=False)

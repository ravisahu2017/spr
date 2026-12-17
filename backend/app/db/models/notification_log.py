from enum import Enum
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class NotificationDeliveryStatus(str, Enum):
    """Audit outcome statuses recorded for every dispatched notification."""

    SENT = "sent"
    FALLBACK_SMS_SENT = "fallback_sms_sent"
    OPENED_IN_USER_WHATSAPP = "opened_in_user_whatsapp"
    FAILED = "failed"
    SKIPPED = "skipped"


class NotificationLog(TimestampMixin, Base):
    """Centralized audit log of every WhatsApp / SMS notification across modules."""

    __tablename__ = "notification_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True
    )
    event_key: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    channel_mode: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    recipient_name: Mapped[str] = mapped_column(String(150), nullable=False)
    recipient_phone: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    recipient_role: Mapped[str | None] = mapped_column(String(40), nullable=True)
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    whatsapp_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_message_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fallback_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reference_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reference_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_financial: Mapped[bool] = mapped_column(
        Boolean, default=False, index=True, nullable=False
    )
    triggered_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resent_from_log_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

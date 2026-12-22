from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator

from app.core.validators import normalize_indian_mobile
from app.db.models.notification_log import NotificationDeliveryStatus
from app.db.models.notification_rule import (
    NotificationAudience,
    NotificationCategory,
    NotificationChannelMode,
)
from app.db.models.user import UserRole


class InternalRecipientCandidate(BaseModel):
    """Active staff member resolved for an internal notification role."""

    user_id: int
    full_name: str
    phone: str
    role: UserRole
    resolved_from_fallback: bool = False


class InternalRecipientGroup(BaseModel):
    """Available recipients for one selectable internal team role."""

    role: UserRole
    label: str
    fallback_to_owner: bool = False
    candidates: list[InternalRecipientCandidate] = Field(default_factory=list)


class NotificationRuleResponse(BaseModel):
    """Serialized Owner-configurable notification event rule."""

    id: int
    event_key: str
    title: str
    category: NotificationCategory
    audience: NotificationAudience
    description: str
    default_mode: NotificationChannelMode
    is_enabled: bool
    is_financial: bool
    default_recipient_roles: list[UserRole] = Field(default_factory=list)
    whatsapp_template_name: str | None = None
    sms_dlt_template_id: str | None = None
    message_template: str
    sort_order: int
    updated_at: datetime


class NotificationRuleUpdateRequest(BaseModel):
    """Owner payload to toggle, switch channel mode, or update templates on a rule."""

    default_mode: NotificationChannelMode | None = None
    is_enabled: bool | None = None
    default_recipient_roles: list[UserRole] | None = None
    whatsapp_template_name: str | None = Field(default=None, max_length=100)
    sms_dlt_template_id: str | None = Field(default=None, max_length=64)
    message_template: str | None = Field(default=None, min_length=5, max_length=2000)


class NotificationDispatchRequest(BaseModel):
    """Request payload for 1-click ERP notification dispatch or WhatsApp share."""

    event_key: str = Field(min_length=2, max_length=64)
    project_id: int | None = None
    recipient_name: str = Field(default="", max_length=150)
    recipient_phone: str = Field(default="", max_length=24)
    recipient_role: str | None = Field(default=None, max_length=40)
    target_role: UserRole | None = None
    channel_mode: NotificationChannelMode | None = None
    custom_message: str | None = Field(default=None, max_length=2000)
    context: dict[str, Any] = Field(default_factory=dict)
    reference_type: str | None = Field(default=None, max_length=40)
    reference_id: int | None = None

    @field_validator("recipient_phone")
    @classmethod
    def _validate_recipient_phone(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            return ""
        return normalize_indian_mobile(cleaned)


class NotificationLogResponse(BaseModel):
    """Serialized notification delivery audit log entry."""

    id: int
    project_id: int | None = None
    event_key: str
    category: NotificationCategory
    channel_mode: NotificationChannelMode
    recipient_name: str
    recipient_phone: str
    recipient_role: str | None = None
    message_text: str
    whatsapp_url: str | None = None
    status: NotificationDeliveryStatus
    provider_name: str
    provider_message_id: str | None = None
    fallback_used: bool
    fallback_reason: str | None = None
    error_message: str | None = None
    reference_type: str | None = None
    reference_id: int | None = None
    is_financial: bool
    triggered_by_user_id: int | None = None
    resent_from_log_id: int | None = None
    created_at: datetime


class NotificationDispatchResponse(BaseModel):
    """Outcome of dispatching a 3-mode notification, including optional `wa.me` link."""

    log: NotificationLogResponse
    whatsapp_url: str | None = None
    rule_disabled: bool = False


class NotificationResendRequest(BaseModel):
    """Optional channel mode override when resending a failed/historical log entry."""

    channel_mode: NotificationChannelMode | None = None


class NotificationHubBoardResponse(BaseModel):
    """Aggregated summary metrics, delivery audit logs, and Owner rules."""

    provider_mode: str
    total_count: int
    sent_count: int
    fallback_sms_count: int
    user_whatsapp_count: int
    failed_count: int
    logs: list[NotificationLogResponse] = Field(default_factory=list)
    rules: list[NotificationRuleResponse] = Field(default_factory=list)

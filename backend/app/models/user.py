from datetime import datetime
from pydantic import BaseModel, Field, field_validator

from app.core.validators import (
    normalize_indian_mobile,
    validate_optional_email,
    validate_optional_min_text,
    validate_required_text,
)
from app.db.models.user import UserRole


class RoleCapabilities(BaseModel):
    """Explicit permission flags derived from a user's RBAC role."""

    can_view_sales_pricing: bool
    can_view_profit_margins: bool
    can_manage_users: bool
    can_log_site_progress: bool
    can_modify_verified_site_logs: bool
    can_delete_audit_trails: bool
    can_manage_pos: bool
    can_verify_grn: bool
    can_manage_unit_inventory: bool
    can_manage_collections: bool


class UserResponse(BaseModel):
    """Public representation of a staff user account."""

    id: int
    full_name: str
    phone: str
    email: str | None = None
    role: UserRole
    assigned_project_ids: list[int] = Field(default_factory=list)
    is_active: bool
    capabilities: RoleCapabilities
    created_at: datetime


class UserCreateRequest(BaseModel):
    """Owner-only payload to create a new staff account."""

    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    email: str | None = Field(default=None, max_length=255)
    role: UserRole
    password: str = Field(min_length=6, max_length=128)
    assigned_project_ids: list[int] = Field(default_factory=list)
    is_active: bool = True

    @field_validator("full_name")
    @classmethod
    def _validate_full_name(cls, value: str) -> str:
        return validate_required_text(value, "Full name", min_len=2)

    @field_validator("phone")
    @classmethod
    def _validate_phone(cls, value: str) -> str:
        return normalize_indian_mobile(value)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        return validate_optional_email(value)


class UserUpdateRequest(BaseModel):
    """Owner-only payload to update an existing staff account."""

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    role: UserRole | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128)
    assigned_project_ids: list[int] | None = None
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def _validate_full_name(cls, value: str | None) -> str | None:
        return validate_optional_min_text(value, "Full name", min_len=2)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        return validate_optional_email(value)

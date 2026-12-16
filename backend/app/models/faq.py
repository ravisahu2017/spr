from datetime import datetime
from pydantic import BaseModel, Field, field_validator

from app.db.models.faq_item import FaqModule
from app.db.models.user import UserRole


class FaqItemBase(BaseModel):
    question: str = Field(min_length=5, max_length=255)
    answer_summary: str = Field(min_length=5, max_length=2000)
    steps: list[str] = Field(default_factory=list, max_length=15)
    module: FaqModule
    target_roles: list[UserRole] = Field(min_length=1)
    action_label: str | None = Field(default=None, max_length=80)
    action_route: str | None = Field(default=None, max_length=120)
    keywords: str | None = Field(default=None, max_length=255)
    sort_order: int = Field(default=100, ge=0, le=10000)

    @field_validator("action_route")
    @classmethod
    def validate_route(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not cleaned.startswith("/") or cleaned.startswith("//"):
            raise ValueError("Action route must be an internal path starting with '/'.")
        return cleaned

    @field_validator("steps")
    @classmethod
    def clean_steps(cls, value: list[str]) -> list[str]:
        return [s.strip() for s in value if s and s.strip()]


class FaqItemCreateRequest(FaqItemBase):
    """Owner request to add a custom SOP / FAQ entry."""


class FaqItemUpdateRequest(BaseModel):
    """Owner request to edit or deactivate an FAQ entry."""

    question: str | None = Field(default=None, min_length=5, max_length=255)
    answer_summary: str | None = Field(default=None, min_length=5, max_length=2000)
    steps: list[str] | None = Field(default=None, max_length=15)
    module: FaqModule | None = None
    target_roles: list[UserRole] | None = Field(default=None, min_length=1)
    action_label: str | None = Field(default=None, max_length=80)
    action_route: str | None = Field(default=None, max_length=120)
    keywords: str | None = Field(default=None, max_length=255)
    sort_order: int | None = Field(default=None, ge=0, le=10000)
    is_active: bool | None = None

    @field_validator("action_route")
    @classmethod
    def validate_route(cls, value: str | None) -> str | None:
        return FaqItemBase.validate_route(value)


class FaqItemResponse(BaseModel):
    id: int
    question: str
    answer_summary: str
    steps: list[str]
    module: FaqModule
    target_roles: list[UserRole]
    action_label: str | None
    action_route: str | None
    keywords: str | None
    sort_order: int
    is_active: bool
    updated_at: datetime

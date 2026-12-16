from datetime import datetime
from pydantic import BaseModel, Field

from app.db.models.master_option import MasterCategory


class MasterOptionCreateRequest(BaseModel):
    """Owner request to add a dropdown option in a MasterCategory."""

    category: MasterCategory
    code: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    sort_order: int = Field(default=100, ge=0, le=10000)


class MasterOptionUpdateRequest(BaseModel):
    """Owner request to edit, reorder, or activate/deactivate a dropdown option."""

    label: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    sort_order: int | None = Field(default=None, ge=0, le=10000)
    is_active: bool | None = None


class MasterOptionResponse(BaseModel):
    """Serialized MasterOption dropdown item."""

    id: int
    category: MasterCategory
    code: str
    label: str
    description: str | None = None
    sort_order: int
    is_default: bool
    is_active: bool
    updated_at: datetime

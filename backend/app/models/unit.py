from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.validators import (
    validate_optional_indian_mobile,
    validate_optional_min_text,
    validate_required_text,
)
from app.db.models.building_floor import FloorType
from app.db.models.unit import UnitStatus


class UnitCreateRequest(BaseModel):
    """Request payload to register a single unit on a building floor."""

    floor_id: int = Field(gt=0)
    unit_number: str = Field(min_length=1, max_length=40)
    unit_type: str = Field(min_length=1, max_length=24)
    carpet_area_sqft: float = Field(gt=0)
    super_built_up_area_sqft: float = Field(gt=0)
    facing: str | None = Field(default=None, max_length=40)
    rate_per_sqft: float = Field(default=0.0, ge=0)
    plc_amount: float = Field(default=0.0, ge=0)
    parking_charges: float = Field(default=0.0, ge=0)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("unit_number", "unit_type")
    @classmethod
    def _validate_unit_texts(cls, value: str) -> str:
        return validate_required_text(value, "Unit field", min_len=1)

    @model_validator(mode="after")
    def validate_areas(self) -> "UnitCreateRequest":
        if self.super_built_up_area_sqft < self.carpet_area_sqft:
            raise ValueError(
                "Super built-up area must be greater than or equal to carpet area."
            )
        return self


class UnitFloorBatchCreateRequest(BaseModel):
    """Batch-create sequentially numbered units on a single floor."""

    floor_id: int = Field(gt=0)
    prefix: str = Field(min_length=1, max_length=20)
    start_number: int = Field(default=1, ge=1, le=999)
    count: int = Field(ge=1, le=30)
    pad_width: int = Field(default=2, ge=1, le=4)
    unit_type: str = Field(min_length=1, max_length=24)
    carpet_area_sqft: float = Field(gt=0)
    super_built_up_area_sqft: float = Field(gt=0)
    facing: str | None = Field(default=None, max_length=40)
    rate_per_sqft: float = Field(default=0.0, ge=0)
    plc_amount: float = Field(default=0.0, ge=0)
    parking_charges: float = Field(default=0.0, ge=0)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("prefix", "unit_type")
    @classmethod
    def _validate_batch_texts(cls, value: str) -> str:
        return validate_required_text(value, "Unit field", min_len=1)

    @model_validator(mode="after")
    def validate_areas(self) -> "UnitFloorBatchCreateRequest":
        if self.super_built_up_area_sqft < self.carpet_area_sqft:
            raise ValueError(
                "Super built-up area must be greater than or equal to carpet area."
            )
        return self


class UnitUpdateRequest(BaseModel):
    """Request payload to edit unit dimensions, facing, or pricing."""

    unit_number: str | None = Field(default=None, min_length=1, max_length=40)
    unit_type: str | None = Field(default=None, min_length=1, max_length=24)
    carpet_area_sqft: float | None = Field(default=None, gt=0)
    super_built_up_area_sqft: float | None = Field(default=None, gt=0)
    facing: str | None = Field(default=None, max_length=40)
    rate_per_sqft: float | None = Field(default=None, ge=0)
    plc_amount: float | None = Field(default=None, ge=0)
    parking_charges: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=1000)


class UnitHoldRequest(BaseModel):
    """Request payload to place an available unit on soft token hold."""

    prospect_name: str = Field(min_length=2, max_length=150)
    prospect_phone: str | None = Field(default=None, max_length=20)
    hold_hours: int = Field(default=48, ge=1, le=336)
    hold_expires_at: datetime | None = None
    hold_notes: str | None = Field(default=None, max_length=1000)

    @field_validator("prospect_name")
    @classmethod
    def _validate_prospect_name(cls, value: str) -> str:
        return validate_required_text(value, "Prospect name", min_len=2)

    @field_validator("prospect_phone")
    @classmethod
    def _validate_prospect_phone(cls, value: str | None) -> str | None:
        return validate_optional_indian_mobile(value)


class UnitTransitionRequest(BaseModel):
    """Request payload to transition unit inventory status."""

    target_status: UnitStatus
    buyer_name_ref: str | None = Field(default=None, max_length=150)
    prospect_name: str | None = Field(default=None, max_length=150)
    prospect_phone: str | None = Field(default=None, max_length=20)
    hold_hours: int = Field(default=48, ge=1, le=336)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("buyer_name_ref", "prospect_name")
    @classmethod
    def _validate_names(cls, value: str | None) -> str | None:
        return validate_optional_min_text(value, "Buyer / Prospect name", min_len=2)

    @field_validator("prospect_phone")
    @classmethod
    def _validate_prospect_phone(cls, value: str | None) -> str | None:
        return validate_optional_indian_mobile(value)


class UnitResponse(BaseModel):
    """Serialized unit inventory card including computed pricing & hold countdown."""

    id: int
    project_id: int
    floor_id: int
    floor_name: str
    floor_type: FloorType
    floor_number: int
    floor_sort_order: int
    unit_number: str
    unit_type: str
    carpet_area_sqft: float
    super_built_up_area_sqft: float
    facing: str | None
    rate_per_sqft: float
    plc_amount: float
    parking_charges: float
    base_price: float
    indicative_total: float
    status: UnitStatus
    hold_prospect_name: str | None
    hold_prospect_phone: str | None
    hold_notes: str | None
    hold_placed_by_name: str | None
    hold_started_at: datetime | None
    hold_expires_at: datetime | None
    hold_remaining_seconds: int | None
    booked_at: datetime | None
    sold_at: datetime | None
    buyer_name_ref: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class UnitInventorySummaryResponse(BaseModel):
    """Aggregate status counts and inventory value across a project."""

    total_units: int
    available_count: int
    on_hold_count: int
    booked_count: int
    sold_count: int
    total_available_value: float
    total_booked_sold_value: float


class FloorUnitGroupResponse(BaseModel):
    """Building floor bucket containing its units for top-down matrix rendering."""

    floor_id: int
    floor_name: str
    floor_type: FloorType
    floor_number: int
    sort_order: int
    units: list[UnitResponse]


class ProjectUnitMatrixResponse(BaseModel):
    """Complete floor-by-floor interactive unit inventory matrix for a project."""

    project_id: int
    project_name: str
    project_code: str
    summary: UnitInventorySummaryResponse
    floors: list[FloorUnitGroupResponse]
    auto_released_holds_count: int = 0

from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator

from app.core.validators import (
    validate_optional_indian_mobile,
    validate_optional_min_text,
    validate_required_text,
)
from app.db.models.payment_plan_template import PaymentPlanType
from app.db.models.unit import UnitStatus
from app.db.models.unit_payment_schedule import ScheduleItemStatus


class CostSheetCreateRequest(BaseModel):
    """Create and persist an itemized unit Cost Sheet quotation."""

    prospect_name: str | None = Field(default=None, max_length=150)
    prospect_phone: str | None = Field(default=None, max_length=20)
    negotiated_rate_per_sqft: float | None = Field(default=None, gt=0)
    discount_amount: float = Field(default=0.0, ge=0)
    plc_amount: float | None = Field(default=None, ge=0)
    parking_charges: float | None = Field(default=None, ge=0)
    maintenance_deposit: float = Field(default=0.0, ge=0)
    gst_percentage: float = Field(default=5.0, ge=0, le=28)
    valid_until: date | None = None
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("prospect_name")
    @classmethod
    def _validate_prospect_name(cls, value: str | None) -> str | None:
        return validate_optional_min_text(value, "Prospect name", min_len=2)

    @field_validator("prospect_phone")
    @classmethod
    def _validate_prospect_phone(cls, value: str | None) -> str | None:
        return validate_optional_indian_mobile(value)


class CostSheetResponse(BaseModel):
    """Serialized itemized Cost Sheet for a sellable unit."""

    id: int
    quote_number: str
    project_id: int
    project_name: str
    project_code: str
    unit_id: int
    unit_number: str
    unit_type: str
    floor_name: str
    facing: str | None = None
    carpet_area_sqft: float
    prospect_name: str | None = None
    prospect_phone: str | None = None
    unit_area_sqft: float
    base_rate_per_sqft: float
    negotiated_rate_per_sqft: float | None = None
    effective_rate_per_sqft: float
    base_price: float
    discount_amount: float
    plc_amount: float
    parking_charges: float
    taxable_subtotal: float
    gst_percentage: float
    gst_amount: float
    maintenance_deposit: float
    total_payable: float
    valid_until: date | None = None
    notes: str | None = None
    created_by_name: str
    created_at: datetime


class PaymentPlanMilestoneInput(BaseModel):
    """Single installment rule inside a PaymentPlanTemplate."""

    label: str = Field(min_length=2, max_length=150)
    percentage: float = Field(gt=0, le=100)
    construction_stage_name: str | None = Field(default=None, max_length=120)
    days_from_booking: int | None = Field(default=None, ge=0, le=1825)
    notes: str | None = Field(default=None, max_length=255)

    @field_validator("label")
    @classmethod
    def _validate_label(cls, value: str) -> str:
        return validate_required_text(value, "Installment name", min_len=2)


class PaymentPlanTemplateCreateRequest(BaseModel):
    """Create a custom CLP or Time-Linked payment plan template summing to 100%."""

    name: str = Field(min_length=3, max_length=150)
    plan_type: PaymentPlanType
    description: str | None = Field(default=None, max_length=500)
    milestones: list[PaymentPlanMilestoneInput] = Field(min_length=1, max_length=25)

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        return validate_required_text(value, "Plan name", min_len=3)


class PaymentPlanMilestoneResponse(BaseModel):
    """Serialized template installment row."""

    id: int
    sequence_order: int
    label: str
    percentage: float
    construction_stage_name: str | None = None
    days_from_booking: int | None = None
    notes: str | None = None


class PaymentPlanTemplateResponse(BaseModel):
    """Serialized reusable Payment Plan template."""

    id: int
    name: str
    plan_type: PaymentPlanType
    description: str | None = None
    is_default: bool
    is_active: bool
    milestones: list[PaymentPlanMilestoneResponse] = Field(default_factory=list)


class AssignUnitPaymentScheduleRequest(BaseModel):
    """Assign a PaymentPlanTemplate to a Unit bound to a Cost Sheet total."""

    template_id: int
    cost_sheet_id: int
    booking_date: date | None = None


class UnitPaymentScheduleItemResponse(BaseModel):
    """Serialized installment row linked to a Sprint 1 milestone or target due date."""

    id: int
    project_id: int
    unit_id: int
    cost_sheet_id: int
    template_id: int
    template_name: str
    sequence_order: int
    label: str
    plan_type: PaymentPlanType
    percentage: float
    amount_due: float
    linked_milestone_id: int | None = None
    linked_milestone_label: str | None = None
    linked_milestone_completion_percentage: int | None = None
    linked_milestone_is_verified: bool | None = None
    construction_stage_name: str | None = None
    days_from_booking: int | None = None
    target_due_date: date | None = None
    status: ScheduleItemStatus
    notes: str | None = None


class UnitSalesDetailResponse(BaseModel):
    """Full Cost Sheets + active Payment Schedule bundle for a selected Unit."""

    unit_id: int
    unit_number: str
    unit_type: str
    unit_status: UnitStatus
    project_id: int
    floor_name: str
    cost_sheets: list[CostSheetResponse] = Field(default_factory=list)
    active_schedule: list[UnitPaymentScheduleItemResponse] = Field(default_factory=list)

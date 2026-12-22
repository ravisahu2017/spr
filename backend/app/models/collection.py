from datetime import date
from pydantic import BaseModel, Field, field_validator

from app.core.validators import (
    normalize_indian_mobile,
    validate_optional_aadhaar_last4,
    validate_optional_email,
    validate_optional_indian_mobile,
    validate_optional_pan,
    validate_required_text,
)
from app.db.models.demand_letter import DemandLetterStatus
from app.db.models.unit import UnitStatus


class BuyerKycUpsertRequest(BaseModel):
    """Create or update Buyer and optional co-applicant KYC details for a unit."""

    unit_id: int
    full_name: str = Field(min_length=2, max_length=150)
    phone: str = Field(min_length=10, max_length=20)
    email: str | None = Field(default=None, max_length=255)
    pan_number: str | None = Field(default=None, max_length=20)
    aadhaar_last4: str | None = Field(default=None, max_length=20)
    address: str | None = Field(default=None, max_length=500)
    co_applicant_name: str | None = Field(default=None, max_length=150)
    co_applicant_phone: str | None = Field(default=None, max_length=20)
    co_applicant_pan: str | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("full_name")
    @classmethod
    def _validate_full_name(cls, value: str) -> str:
        return validate_required_text(value, "Primary buyer name", min_len=2)

    @field_validator("phone")
    @classmethod
    def _validate_phone(cls, value: str) -> str:
        return normalize_indian_mobile(value)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        return validate_optional_email(value)

    @field_validator("pan_number", "co_applicant_pan")
    @classmethod
    def _validate_pan(cls, value: str | None) -> str | None:
        return validate_optional_pan(value)

    @field_validator("aadhaar_last4")
    @classmethod
    def _validate_aadhaar_last4(cls, value: str | None) -> str | None:
        return validate_optional_aadhaar_last4(value)

    @field_validator("co_applicant_phone")
    @classmethod
    def _validate_co_phone(cls, value: str | None) -> str | None:
        return validate_optional_indian_mobile(value)


class BuyerKycResponse(BaseModel):
    """Serialized Buyer & co-applicant KYC profile."""

    id: int
    project_id: int
    unit_id: int
    unit_number: str
    floor_name: str
    full_name: str
    phone: str
    email: str | None = None
    pan_number: str | None = None
    aadhaar_last4: str | None = None
    address: str | None = None
    co_applicant_name: str | None = None
    co_applicant_phone: str | None = None
    co_applicant_pan: str | None = None
    notes: str | None = None


class DemandLetterResponse(BaseModel):
    """Serialized milestone-triggered or due-date Payment Demand Letter."""

    id: int
    demand_number: str
    project_id: int
    project_name: str
    project_code: str
    unit_id: int
    unit_number: str
    floor_name: str
    buyer_id: int | None = None
    buyer_name: str
    buyer_phone: str | None = None
    buyer_address: str | None = None
    schedule_item_id: int
    linked_milestone_id: int | None = None
    milestone_label: str
    demand_date: date
    due_date: date
    is_overdue: bool
    demand_amount: float
    amount_paid: float
    balance_remaining: float
    status: DemandLetterStatus
    notes: str | None = None


class BuyerPaymentCreateRequest(BaseModel):
    """Record a split-mode payment received from a buyer."""

    unit_id: int
    demand_letter_id: int | None = None
    payment_date: date
    amount_received: float = Field(gt=0)
    payment_mode: str = Field(min_length=2, max_length=32)
    reference_number: str | None = Field(default=None, max_length=80)
    bank_name: str | None = Field(default=None, max_length=120)
    override_balance_cap: bool = False
    notes: str | None = Field(default=None, max_length=1000)


class BuyerPaymentResponse(BaseModel):
    """Serialized buyer payment entry with sequential receipt number."""

    id: int
    receipt_number: str
    project_id: int
    project_name: str
    project_code: str
    unit_id: int
    unit_number: str
    floor_name: str
    buyer_id: int | None = None
    buyer_name: str
    buyer_phone: str | None = None
    buyer_pan: str | None = None
    buyer_address: str | None = None
    demand_letter_id: int | None = None
    demand_number: str | None = None
    payment_date: date
    amount_received: float
    payment_mode: str
    reference_number: str | None = None
    bank_name: str | None = None
    recorded_by_name: str
    notes: str | None = None


class UnitCollectionLedgerRowResponse(BaseModel):
    """Per-unit buyer receivable summary in the Collections Ledger."""

    unit_id: int
    unit_number: str
    floor_name: str
    unit_type: str
    unit_status: UnitStatus
    buyer_id: int | None = None
    buyer_name: str
    buyer_phone: str | None = None
    co_applicant_name: str | None = None
    total_unit_cost: float
    total_demanded: float
    total_collected: float
    balance_due: float
    overdue_amount: float
    has_overdue: bool
    next_due_label: str | None = None


class DemandTriggerSummaryResponse(BaseModel):
    """Result summary after syncing milestone and schedule demand letters."""

    demands_created: int
    created_demand_numbers: list[str] = Field(default_factory=list)


class ProjectCollectionBoardResponse(BaseModel):
    """Aggregated Buyer Collections, Demand Letters, and Receipt Register."""

    project_id: int
    project_name: str
    project_code: str
    booked_units_count: int
    total_receivable: float
    total_demanded: float
    total_collected: float
    pending_balance: float
    overdue_amount: float
    overdue_demands_count: int
    unit_ledger: list[UnitCollectionLedgerRowResponse] = Field(default_factory=list)
    demand_letters: list[DemandLetterResponse] = Field(default_factory=list)
    payments: list[BuyerPaymentResponse] = Field(default_factory=list)
    buyers: list[BuyerKycResponse] = Field(default_factory=list)

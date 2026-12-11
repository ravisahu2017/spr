from datetime import date, datetime
from pydantic import BaseModel, Field

from app.db.models.contractor_bill import ContractorBillStatus, ContractorBillType
from app.db.models.contractor_payment import ContractorPaymentMode
from app.db.models.contractor_work_order import WorkOrderStatus
from app.db.models.vendor_contractor import VendorType


class VendorContractorCreateRequest(BaseModel):
    """Create a contractor or material supplier entry."""

    name: str = Field(min_length=2, max_length=150)
    vendor_type: VendorType
    contact_person: str | None = Field(default=None, max_length=120)
    phone: str = Field(min_length=8, max_length=20)
    email: str | None = Field(default=None, max_length=255)
    pan_number: str | None = Field(default=None, max_length=20)
    gst_number: str | None = Field(default=None, max_length=20)
    bank_account_name: str | None = Field(default=None, max_length=150)
    bank_account_number: str | None = Field(default=None, max_length=40)
    bank_ifsc: str | None = Field(default=None, max_length=20)
    bank_name: str | None = Field(default=None, max_length=120)
    agreed_rate_summary: str | None = Field(default=None, max_length=255)
    credit_terms_days: int = Field(default=30, ge=0, le=365)
    supplied_categories: str | None = Field(default=None, max_length=255)
    city: str = Field(default="Ghaziabad", max_length=80)


class VendorContractorUpdateRequest(BaseModel):
    """Update contractor/supplier bank, tax, or active details."""

    contact_person: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, min_length=8, max_length=20)
    email: str | None = Field(default=None, max_length=255)
    pan_number: str | None = Field(default=None, max_length=20)
    gst_number: str | None = Field(default=None, max_length=20)
    bank_account_name: str | None = Field(default=None, max_length=150)
    bank_account_number: str | None = Field(default=None, max_length=40)
    bank_ifsc: str | None = Field(default=None, max_length=20)
    bank_name: str | None = Field(default=None, max_length=120)
    agreed_rate_summary: str | None = Field(default=None, max_length=255)
    credit_terms_days: int | None = Field(default=None, ge=0, le=365)
    supplied_categories: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None


class VendorContractorResponse(BaseModel):
    """Serialized vendor/contractor directory record."""

    id: int
    name: str
    vendor_type: VendorType
    contact_person: str | None = None
    phone: str
    email: str | None = None
    pan_number: str | None = None
    gst_number: str | None = None
    bank_account_name: str | None = None
    bank_account_number: str | None = None
    bank_ifsc: str | None = None
    bank_name: str | None = None
    agreed_rate_summary: str | None = None
    credit_terms_days: int = 30
    supplied_categories: str | None = None
    city: str
    is_active: bool


class ContractorWorkOrderCreateRequest(BaseModel):
    """Issue a work order to a contractor for a project."""

    vendor_id: int
    scope_description: str = Field(min_length=3, max_length=300)
    contract_amount: float = Field(gt=0)
    retention_percentage: float = Field(default=5.0, ge=0, le=25)
    notes: str | None = Field(default=None, max_length=1000)


class ContractorWorkOrderResponse(BaseModel):
    """Serialized contractor work order."""

    id: int
    work_order_number: str
    project_id: int
    vendor_id: int
    vendor_name: str
    vendor_type: VendorType
    scope_description: str
    contract_amount: float
    retention_percentage: float
    status: WorkOrderStatus
    notes: str | None = None
    created_at: datetime


class ContractorBillCreateRequest(BaseModel):
    """Create a milestone-linked bill, advance, or retention release."""

    work_order_id: int
    linked_milestone_id: int | None = None
    bill_type: ContractorBillType = ContractorBillType.MILESTONE_TRANCHE
    bill_date: date
    gross_amount: float = Field(gt=0)
    retention_held: float | None = Field(default=None, ge=0)
    advance_adjusted: float = Field(default=0.0, ge=0)
    notes: str | None = Field(default=None, max_length=1000)


class ContractorBillResponse(BaseModel):
    """Serialized contractor bill with milestone gate readiness."""

    id: int
    bill_number: str
    project_id: int
    work_order_id: int
    work_order_number: str
    vendor_id: int
    vendor_name: str
    linked_milestone_id: int | None = None
    milestone_label: str | None = None
    milestone_completion_percentage: int | None = None
    milestone_is_verified: bool | None = None
    milestone_gate_passed: bool
    bill_type: ContractorBillType
    bill_date: date
    gross_amount: float
    retention_held: float
    advance_adjusted: float
    net_payable: float
    amount_paid: float
    balance_remaining: float
    status: ContractorBillStatus
    approved_at: datetime | None = None
    notes: str | None = None


class ContractorPaymentCreateRequest(BaseModel):
    """Record a payment disbursement against an approved contractor bill."""

    bill_id: int
    payment_date: date
    amount_paid: float = Field(gt=0)
    payment_mode: ContractorPaymentMode
    reference_number: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=1000)


class ContractorPaymentResponse(BaseModel):
    """Serialized contractor payment entry."""

    id: int
    payment_number: str
    project_id: int
    vendor_id: int
    vendor_name: str
    bill_id: int
    bill_number: str
    payment_date: date
    amount_paid: float
    payment_mode: ContractorPaymentMode
    reference_number: str | None = None
    recorded_by_name: str
    notes: str | None = None


class VendorLedgerSummaryResponse(BaseModel):
    """Financial summary per contractor/vendor on a project."""

    vendor_id: int
    vendor_name: str
    vendor_type: VendorType
    total_contract_value: float
    total_gross_billed: float
    advances_paid: float
    retention_held_balance: float
    total_paid: float
    net_balance_payable: float
    pending_approval_amount: float


class ProjectContractorBoardResponse(BaseModel):
    """Aggregated contractor ledger, work orders, bills, and payouts for a project."""

    project_id: int
    project_name: str
    project_code: str
    active_work_orders_count: int
    total_paid_amount: float
    total_retention_held: float
    total_net_payable: float
    pending_bills_count: int
    vendor_ledger: list[VendorLedgerSummaryResponse] = Field(default_factory=list)
    work_orders: list[ContractorWorkOrderResponse] = Field(default_factory=list)
    bills: list[ContractorBillResponse] = Field(default_factory=list)
    payments: list[ContractorPaymentResponse] = Field(default_factory=list)

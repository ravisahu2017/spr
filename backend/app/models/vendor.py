from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator

from app.core.validators import (
    normalize_indian_mobile,
    validate_optional_email,
    validate_optional_gstin,
    validate_optional_ifsc,
    validate_optional_indian_mobile,
    validate_optional_pan,
    validate_required_text,
)
from app.db.models.goods_receipt_note import GRNVerificationStatus
from app.db.models.vendor_bill import VendorBillStatus, VendorBillType
from app.models.inventory import PurchaseOrderResponse


class SupplierCreateRequest(BaseModel):
    """Register a material supplier in the dedicated Vendors directory."""

    name: str = Field(min_length=2, max_length=150)
    contact_person: str | None = Field(default=None, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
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
    opening_balance: float = Field(default=0.0)
    opening_balance_date: date | None = None
    opening_balance_notes: str | None = Field(default=None, max_length=255)

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        return validate_required_text(value, "Supplier name", min_len=2)

    @field_validator("phone")
    @classmethod
    def _validate_phone(cls, value: str) -> str:
        return normalize_indian_mobile(value)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        return validate_optional_email(value)

    @field_validator("pan_number")
    @classmethod
    def _validate_pan(cls, value: str | None) -> str | None:
        return validate_optional_pan(value)

    @field_validator("gst_number")
    @classmethod
    def _validate_gst(cls, value: str | None) -> str | None:
        return validate_optional_gstin(value)

    @field_validator("bank_ifsc")
    @classmethod
    def _validate_ifsc(cls, value: str | None) -> str | None:
        return validate_optional_ifsc(value)


class SupplierUpdateRequest(BaseModel):
    """Update material supplier tax, bank, credit terms, or active status."""

    contact_person: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, min_length=10, max_length=20)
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
    opening_balance: float | None = None
    opening_balance_date: date | None = None
    opening_balance_notes: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None

    @field_validator("phone")
    @classmethod
    def _validate_phone(cls, value: str | None) -> str | None:
        return validate_optional_indian_mobile(value)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        return validate_optional_email(value)

    @field_validator("pan_number")
    @classmethod
    def _validate_pan(cls, value: str | None) -> str | None:
        return validate_optional_pan(value)

    @field_validator("gst_number")
    @classmethod
    def _validate_gst(cls, value: str | None) -> str | None:
        return validate_optional_gstin(value)

    @field_validator("bank_ifsc")
    @classmethod
    def _validate_ifsc(cls, value: str | None) -> str | None:
        return validate_optional_ifsc(value)


class VendorBillGrnAllocationRequest(BaseModel):
    """GRN quantity allocation for 3-way invoice matching."""

    grn_id: int
    billed_quantity: float = Field(gt=0)


class VendorBillGrnAllocationResponse(BaseModel):
    """Serialized GRN allocation linked to a VendorBill."""

    grn_id: int
    grn_number: str
    challan_number: str
    received_quantity: float
    billed_quantity: float
    verification_status: GRNVerificationStatus


class VendorBillCreateRequest(BaseModel):
    """Record a 3-way matched Vendor Invoice (PO + Verified GRNs) or PO Advance."""

    purchase_order_id: int
    bill_type: VendorBillType = VendorBillType.INVOICE
    vendor_invoice_number: str = Field(min_length=2, max_length=80)
    bill_date: date
    due_date: date | None = None
    base_amount: float = Field(gt=0)
    gst_amount: float = Field(default=0.0, ge=0)
    tds_deducted: float = Field(default=0.0, ge=0)
    debit_note_amount: float = Field(default=0.0, ge=0)
    advance_adjusted: float = Field(default=0.0, ge=0)
    grn_allocations: list[VendorBillGrnAllocationRequest] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=1000)


class VendorBillResponse(BaseModel):
    """Serialized vendor bill / PO advance with 3-way match audit links."""

    id: int
    bill_number: str
    project_id: int
    vendor_id: int
    vendor_name: str
    purchase_order_id: int
    po_number: str
    material_name: str
    material_unit: str
    bill_type: VendorBillType
    vendor_invoice_number: str
    bill_date: date
    due_date: date
    is_overdue: bool
    invoiced_quantity: float
    base_amount: float
    gst_amount: float
    tds_deducted: float
    debit_note_amount: float
    advance_adjusted: float
    net_payable: float
    amount_paid: float
    balance_remaining: float
    status: VendorBillStatus
    approved_at: datetime | None = None
    grn_links: list[VendorBillGrnAllocationResponse] = Field(default_factory=list)
    notes: str | None = None


class VendorPaymentCreateRequest(BaseModel):
    """Record a split-mode payment against an approved vendor bill."""

    bill_id: int
    payment_date: date
    amount_paid: float = Field(gt=0)
    payment_mode: str = Field(min_length=2, max_length=32)
    reference_number: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)


class VendorPaymentResponse(BaseModel):
    """Serialized vendor payment disbursement."""

    id: int
    payment_number: str
    project_id: int
    vendor_id: int
    vendor_name: str
    bill_id: int
    bill_number: str
    vendor_invoice_number: str
    payment_date: date
    amount_paid: float
    payment_mode: str
    reference_number: str | None = None
    recorded_by_name: str
    notes: str | None = None


class EligibleGrnForBillingResponse(BaseModel):
    """PO-linked GRN with remaining billable quantity for 3-way matching."""

    grn_id: int
    grn_number: str
    purchase_order_id: int
    po_number: str
    vendor_id: int | None = None
    vendor_name: str
    material_name: str
    material_unit: str
    challan_number: str
    received_at: datetime
    verification_status: GRNVerificationStatus
    received_quantity: float
    already_billed_quantity: float
    remaining_billable_quantity: float
    po_unit_rate: float


class VendorPayableLedgerRowResponse(BaseModel):
    """Project-level accounts payable summary for a material supplier."""

    vendor_id: int
    vendor_name: str
    credit_terms_days: int
    supplied_categories: str | None = None
    opening_balance: float = 0.0
    opening_balance_date: date | None = None
    total_po_value: float
    verified_grn_value: float
    total_invoiced: float
    advances_paid: float
    total_paid: float
    outstanding_payable: float
    pending_approval_amount: float
    overdue_amount: float
    overdue_bills_count: int


class ProjectVendorBoardResponse(BaseModel):
    """Aggregated Procurement-to-Pay ledger, POs, GRNs, Bills, and Payouts."""

    project_id: int
    project_name: str
    project_code: str
    active_pos_count: int
    total_po_value: float
    total_verified_grn_value: float
    total_invoiced_amount: float
    total_paid_amount: float
    total_outstanding_payable: float
    pending_bills_count: int
    overdue_bills_count: int
    vendor_ledger: list[VendorPayableLedgerRowResponse] = Field(default_factory=list)
    purchase_orders: list[PurchaseOrderResponse] = Field(default_factory=list)
    eligible_grns: list[EligibleGrnForBillingResponse] = Field(default_factory=list)
    bills: list[VendorBillResponse] = Field(default_factory=list)
    payments: list[VendorPaymentResponse] = Field(default_factory=list)

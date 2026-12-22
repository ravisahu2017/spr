from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, field_validator


BillKind = Literal["contractor", "vendor"]


class ApprovalProjectSummary(BaseModel):
    """Lightweight project descriptor returned for the Approvals multi-project checker."""

    id: int
    code: str
    name: str


class ApprovalBillItemResponse(BaseModel):
    """Normalized Contractor or Material Supplier bill row inside the Payment Approvals queue."""

    key: str
    bill_kind: BillKind
    bill_id: int
    bill_number: str
    project_id: int
    project_code: str
    project_name: str
    vendor_id: int
    vendor_name: str
    reference_label: str
    bill_type: str
    bill_date: date
    due_date: date | None = None
    gross_amount: float
    deductions_amount: float
    net_payable: float
    amount_paid: float
    balance_remaining: float
    status: str
    is_overdue: bool
    gate_passed: bool
    gate_summary: str | None = None
    notes: str | None = None


class ApprovalQueueResponse(BaseModel):
    """Unified multi-project Contractor + Supplier payment approval & payout queue."""

    accessible_projects: list[ApprovalProjectSummary]
    selected_project_ids: list[int]
    pending_count: int
    pending_amount: float
    pending_contractor_count: int
    pending_vendor_count: int
    ready_to_pay_count: int
    ready_to_pay_amount: float
    overdue_count: int
    overdue_amount: float
    items: list[ApprovalBillItemResponse]


class BatchBillRef(BaseModel):
    """Identifier pointing to a ContractorBill or VendorBill."""

    bill_kind: BillKind
    bill_id: int = Field(gt=0)


class BatchApproveRequest(BaseModel):
    """Batch-approve multiple Contractor and/or Material Supplier bills across projects."""

    items: list[BatchBillRef] = Field(min_length=1, max_length=100)


class BatchApproveBlockedItem(BaseModel):
    """Bill that could not be approved during batch approval along with its reason."""

    bill_kind: BillKind
    bill_id: int
    bill_number: str
    detail: str


class BatchApproveResponse(BaseModel):
    """Summary of batch approval across Contractor and Supplier bills."""

    approved_count: int
    approved_keys: list[str]
    blocked: list[BatchApproveBlockedItem]


class BatchPayRequest(BaseModel):
    """Issue a single consolidated Cheque/UTR payout across multiple bills of one Vendor/Contractor."""

    bill_kind: BillKind
    vendor_id: int = Field(gt=0)
    bill_ids: list[int] = Field(min_length=1, max_length=100)
    payment_date: date
    payment_mode: str = Field(min_length=2, max_length=32)
    reference_number: str | None = Field(default=None, max_length=80)
    total_amount: float | None = Field(default=None, gt=0)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("bill_ids")
    @classmethod
    def _deduplicate_bill_ids(cls, value: list[int]) -> list[int]:
        deduped = list(dict.fromkeys(value))
        if not deduped or any(bid <= 0 for bid in deduped):
            raise ValueError("Select at least one valid bill to pay.")
        return deduped


class BatchPayResponse(BaseModel):
    """Summary of a consolidated payout recorded across multiple bills."""

    bill_kind: BillKind
    vendor_id: int
    vendor_name: str
    payment_mode: str
    reference_number: str | None = None
    total_paid: float
    bills_paid_count: int
    payment_numbers: list[str]

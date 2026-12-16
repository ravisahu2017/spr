from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field

from app.db.models.contractor_bill import ContractorBillStatus, ContractorBillType
from app.db.models.project import ProjectStatus
from app.db.models.vendor_bill import VendorBillStatus, VendorBillType


class ProjectProgressSummary(BaseModel):
    """Per-project construction completion, spend vs budget, and alert counts."""

    project_id: int
    project_name: str
    project_code: str
    status: ProjectStatus
    plot_address: str
    floor_count: int
    overall_completion_percentage: int
    completed_milestones: int
    in_progress_milestones: int
    total_milestones: int
    boq_estimated_budget: float
    contractor_contract_value: float
    total_estimated_budget: float
    material_procurement_spend: float
    contractor_paid_amount: float
    vendor_paid_amount: float = 0.0
    total_expenditure_to_date: float
    low_stock_alerts_count: int
    boq_overrun_alerts_count: int
    pending_bills_count: int
    pending_bills_amount: float


class KeyStockAlertSummary(BaseModel):
    """Live on-site stock summary item across active projects."""

    project_id: int
    project_code: str
    project_name: str
    material_id: int
    material_code: str
    material_name: str
    category: str
    unit: str
    live_stock_qty: float
    low_stock_threshold: float
    is_low_stock: bool
    is_boq_overrun: bool


class PendingBillSummary(BaseModel):
    """Contractor or vendor bill awaiting approval or payout across projects."""

    bill_id: int
    bill_number: str
    bill_category: Literal["contractor", "vendor"] = "contractor"
    project_id: int
    project_code: str
    vendor_name: str
    bill_type: ContractorBillType | VendorBillType
    bill_date: date
    net_payable: float
    balance_remaining: float
    status: ContractorBillStatus | VendorBillStatus
    milestone_label: str | None = None
    milestone_gate_passed: bool


class DashboardSitePhotoItem(BaseModel):
    """Recent site progress photo item for Owner feed."""

    photo_id: int
    project_id: int
    project_code: str
    project_name: str
    stage_name: str
    floor_name: str | None = None
    caption: str | None = None
    captured_at: datetime
    image_url: str
    uploaded_by_name: str


class OwnerDashboardResponse(BaseModel):
    """Executive Owner Dashboard payload across all Ghaziabad projects."""

    total_projects: int
    active_projects_count: int
    average_completion_percentage: int
    total_estimated_budget: float
    total_expenditure_to_date: float
    total_material_spend: float
    total_contractor_paid: float
    total_vendor_paid: float = 0.0
    total_low_stock_alerts: int
    total_boq_overruns: int
    total_pending_bills_count: int
    total_pending_bills_amount: float
    total_pending_grns_count: int
    projects: list[ProjectProgressSummary] = Field(default_factory=list)
    key_stock_summary: list[KeyStockAlertSummary] = Field(default_factory=list)
    pending_bills: list[PendingBillSummary] = Field(default_factory=list)
    recent_photos: list[DashboardSitePhotoItem] = Field(default_factory=list)

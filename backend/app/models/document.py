from datetime import date, datetime
from pydantic import BaseModel, Field

from app.db.models.generated_document import LegalDocumentType
from app.db.models.unit import UnitStatus, UnitType


class LegalDocumentGenerateRequest(BaseModel):
    """Generate versioned .docx and .pdf files for one of the 5 core templates."""

    unit_id: int
    document_type: LegalDocumentType
    issue_date: date | None = None
    possession_date: date | None = None
    bank_name: str | None = Field(default=None, max_length=150)
    bank_branch: str | None = Field(default=None, max_length=150)
    loan_reference: str | None = Field(default=None, max_length=80)
    override_balance_warning: bool = False
    notes: str | None = Field(default=None, max_length=1000)


class GeneratedDocumentResponse(BaseModel):
    """Audit record for a generated .docx + .pdf legal document."""

    id: int
    document_number: str
    project_id: int
    project_name: str
    project_code: str
    unit_id: int
    unit_number: str
    floor_name: str
    buyer_id: int
    buyer_name: str
    buyer_phone: str
    document_type: LegalDocumentType
    document_title: str
    version: int
    bank_name: str | None = None
    bank_branch: str | None = None
    loan_reference: str | None = None
    issue_date: date
    possession_date: date | None = None
    override_balance_warning: bool
    outstanding_balance_snapshot: float
    generated_by_name: str
    generated_at: datetime
    docx_download_url: str
    pdf_download_url: str
    notes: str | None = None


class UnitDocumentReadinessResponse(BaseModel):
    """Readiness state for a project unit before generating legal documents."""

    unit_id: int
    unit_number: str
    floor_name: str
    unit_type: UnitType
    unit_status: UnitStatus
    has_buyer_kyc: bool
    buyer_name: str | None = None
    has_cost_sheet: bool
    has_payment_schedule: bool
    total_unit_cost: float
    total_collected: float
    outstanding_balance: float


class ProjectDocumentCenterResponse(BaseModel):
    """Legal Document Center payload with unit readiness and audit register."""

    project_id: int
    project_name: str
    project_code: str
    units: list[UnitDocumentReadinessResponse] = Field(default_factory=list)
    documents: list[GeneratedDocumentResponse] = Field(default_factory=list)

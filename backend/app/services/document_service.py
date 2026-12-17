from datetime import date
from typing import Literal
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.buyer import Buyer
from app.db.models.buyer_payment import BuyerPayment
from app.db.models.generated_document import GeneratedDocument, LegalDocumentType
from app.db.models.project import Project
from app.db.models.unit import Unit, UnitStatus
from app.db.models.unit_cost_sheet import UnitCostSheet
from app.db.models.unit_payment_schedule import UnitPaymentSchedule
from app.db.models.user import User, UserRole
from app.db.repositories.buyer_payment_repository import BuyerPaymentRepository
from app.db.repositories.buyer_repository import BuyerRepository
from app.db.repositories.generated_document_repository import (
    GeneratedDocumentRepository,
)
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.unit_cost_sheet_repository import UnitCostSheetRepository
from app.db.repositories.unit_payment_schedule_repository import (
    UnitPaymentScheduleRepository,
)
from app.db.repositories.unit_repository import UnitRepository
from app.models.document import (
    GeneratedDocumentResponse,
    LegalDocumentGenerateRequest,
    ProjectDocumentCenterResponse,
    UnitDocumentReadinessResponse,
)
from app.services.docx_service import (
    LegalDocContent,
    LegalDocSectionTable,
    render_legal_docx,
)
from app.services.pdf_service import (
    _format_inr,
    amount_to_indian_words,
    build_legal_document_pdf,
)
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService
from app.services.storage_service import StorageService

LEGAL_DOC_TITLES: dict[LegalDocumentType, str] = {
    LegalDocumentType.BAYANA_PATRA: "Booking Form & Token Receipt (Bayana Patra)",
    LegalDocumentType.ALLOTMENT_LETTER: "Provisional Allotment Letter",
    LegalDocumentType.BBA: "Builder-Buyer Agreement (BBA)",
    LegalDocumentType.BANK_NOC: "Bank Home Loan No-Objection Certificate (NOC)",
    LegalDocumentType.POSSESSION_LETTER: "Unit Handover & Possession Letter",
}

BOOKED_OR_SOLD = {UnitStatus.BOOKED.value, UnitStatus.SOLD.value}


def to_generated_document_response(
    doc: GeneratedDocument,
) -> GeneratedDocumentResponse:
    unit = doc.unit
    floor = unit.floor if unit else None
    buyer = doc.buyer
    project = doc.project
    doc_type = LegalDocumentType(doc.document_type)
    prefix = f"{settings.API_V1_PREFIX}/documents/{doc.id}"
    return GeneratedDocumentResponse(
        id=doc.id,
        document_number=doc.document_number,
        project_id=doc.project_id,
        project_name=project.name if project else "",
        project_code=project.code if project else "",
        unit_id=doc.unit_id,
        unit_number=unit.unit_number if unit else "",
        floor_name=floor.name if floor else "",
        buyer_id=doc.buyer_id,
        buyer_name=buyer.full_name if buyer else "",
        buyer_phone=buyer.phone if buyer else "",
        document_type=doc_type,
        document_title=LEGAL_DOC_TITLES[doc_type],
        version=doc.version,
        bank_name=doc.bank_name,
        bank_branch=doc.bank_branch,
        loan_reference=doc.loan_reference,
        issue_date=doc.issue_date,
        possession_date=doc.possession_date,
        override_balance_warning=doc.override_balance_warning,
        outstanding_balance_snapshot=doc.outstanding_balance_snapshot,
        generated_by_name=doc.generated_by.full_name if doc.generated_by else "Staff",
        generated_at=doc.created_at,
        docx_download_url=f"{prefix}/docx",
        pdf_download_url=f"{prefix}/pdf",
        notes=doc.notes,
    )


def build_legal_doc_content(
    doc_type: LegalDocumentType,
    document_number: str,
    version: int,
    issue_date: date,
    project: Project,
    unit: Unit,
    buyer: Buyer,
    cost_sheet: UnitCostSheet | None,
    schedule: list[UnitPaymentSchedule],
    payments: list[BuyerPayment],
    total_unit_cost: float,
    total_collected: float,
    bank_name: str | None = None,
    bank_branch: str | None = None,
    loan_reference: str | None = None,
    possession_date: date | None = None,
) -> LegalDocContent:
    """Build single source of truth LegalDocContent shared across .docx and .pdf outputs."""
    floor_name = unit.floor.name if unit.floor else ""
    unit_label = f"Unit {unit.unit_number} ({unit.unit_type.upper().replace('_', ' ')}, {floor_name})"
    outstanding = round(max(0.0, total_unit_cost - total_collected), 2)
    title = LEGAL_DOC_TITLES[doc_type]

    recipient_lines = [
        f"Name: {buyer.full_name}"
        + (f" & {buyer.co_applicant_name} (Co-Applicant)" if buyer.co_applicant_name else ""),
        f"Mobile: {buyer.phone}   |   PAN: {buyer.pan_number or 'On Record'}"
        + (f"   |   Aadhaar Ref: XXXX-{buyer.aadhaar_last4}" if buyer.aadhaar_last4 else ""),
        f"Address: {buyer.address or 'Ghaziabad, Uttar Pradesh'}",
    ]
    recipient_heading = "TO: PROSPECT / ALLOTTEE"

    particulars: list[tuple[str, str]] = [
        ("Developer", "SPR Infra Homes Pvt. Ltd. (Ghaziabad, UP)"),
        ("Project & Location", f"{project.name} ({project.code}) · {project.plot_address}"),
        ("Unit & Floor", unit_label),
        (
            "Dimensions & Facing",
            f"Carpet: {unit.carpet_area_sqft:,.0f} sq.ft | SBA: {unit.super_built_up_area_sqft:,.0f} sq.ft | Facing: {unit.facing or 'Standard'}",
        ),
        (
            "Agreed Consideration",
            f"{_format_inr(total_unit_cost)} ({amount_to_indian_words(total_unit_cost)})"
            + (f" [Quote {cost_sheet.quote_number}]" if cost_sheet else ""),
        ),
        ("Cumulative Received", _format_inr(total_collected)),
        ("Outstanding Balance", _format_inr(outstanding)),
    ]

    clauses: list[str] = []
    subject_line = f"{title} for {unit_label} at {project.name}"
    tables: list[LegalDocSectionTable] = []

    if doc_type == LegalDocumentType.BAYANA_PATRA:
        clauses = [
            f"This Bayana Patra acknowledges token booking expression for {unit_label} in project {project.name}, {project.plot_address}.",
            f"Total indicative/agreed consideration per Cost Sheet is {_format_inr(total_unit_cost)}, against which token/cumulative receipts totaling {_format_inr(total_collected)} have been recorded.",
            "Allottee agrees to execute formal Allotment and submit remaining booking amount within the agreed token validity window, failing which provisional reservation may lapse.",
            "Statutory GST and statutory government charges applicable as per prevailing UP real-estate norms shall be borne by the Buyer.",
        ]
    elif doc_type == LegalDocumentType.ALLOTMENT_LETTER:
        clauses = [
            f"SPR Infra Homes Pvt. Ltd. is pleased to provisionally allot {unit_label} in project {project.name}, {project.plot_address}, in favor of {buyer.full_name}.",
            f"This allotment is subject to timely remittance of installments totaling {_format_inr(total_unit_cost)} as per the linked payment schedule below.",
            f"To date, cumulative payments of {_format_inr(total_collected)} have been credited against the unit ledger, leaving a balance receivable of {_format_inr(outstanding)}.",
            "Transfer, assignment, or structural alteration of the allotted unit prior to final settlement requires prior written consent of SPR Infra Homes Pvt. Ltd.",
        ]
    elif doc_type == LegalDocumentType.BBA:
        clauses = [
            f"This Builder-Buyer Agreement (BBA) sets forth the rights, payment covenants, and construction delivery obligations between SPR Infra Homes Pvt. Ltd. (Developer) and {buyer.full_name} (Allottee) for {unit_label}.",
            f"The Allottee covenants to pay total agreed consideration of {_format_inr(total_unit_cost)} (inclusive of PLC/parking/applicable GST as detailed in Cost Sheet) promptly upon milestone demand intimations.",
            "Construction shall proceed in accordance with approved Ghaziabad building norms; possession shall be offered upon completion of construction, statutory clearances, and full settlement of dues.",
            "In case of delayed milestone payments, interest/holding terms apply per company policy; this agreement is governed by laws of Uttar Pradesh with jurisdiction at Ghaziabad courts.",
        ]
    elif doc_type == LegalDocumentType.BANK_NOC:
        recipient_heading = "TO: THE BRANCH MANAGER / SANCTIONING AUTHORITY"
        recipient_lines = [
            f"Bank / HFC: {bank_name or '-'} ({bank_branch or '-'})",
            f"Loan Application / Sanction Ref: {loan_reference or '-'}",
            f"Applicant / Borrower: {buyer.full_name} (Mobile: {buyer.phone} | PAN: {buyer.pan_number or '-'})",
        ]
        subject_line = f"No-Objection Certificate (NOC) for Home Loan Mortgage of {unit_label}"
        particulars.append(("Lending Institution", f"{bank_name} · {bank_branch}"))
        particulars.append(("Loan Reference #", loan_reference or "-"))
        clauses = [
            f"We confirm that {unit_label} in {project.name} ({project.plot_address}) stands allotted to {buyer.full_name} for a total agreed consideration of {_format_inr(total_unit_cost)}.",
            f"SPR Infra Homes Pvt. Ltd. has NO OBJECTION to {buyer.full_name} mortgaging the aforesaid unit exclusively in favor of {bank_name} ({bank_branch}) as security for the sanctioned housing loan (Ref: {loan_reference}).",
            "All loan disbursements shall be remitted directly to SPR Infra Homes Pvt. Ltd.'s designated project collection account quoting the Unit Number and Demand Letter reference.",
            "Upon receipt of the entire consideration and applicable dues, the Builder shall hand over original title/allotment conveyance documents per bank lien terms.",
        ]
    elif doc_type == LegalDocumentType.POSSESSION_LETTER:
        poss_str = (possession_date or issue_date).strftime("%d-%b-%Y")
        particulars.append(("Possession Handover Date", poss_str))
        clauses = [
            f"SPR Infra Homes Pvt. Ltd. hereby offers and confirms physical possession handover of {unit_label} in {project.name}, {project.plot_address}, to {buyer.full_name} effective {poss_str}.",
            f"Total consideration of {_format_inr(total_unit_cost)} against total collected receipts of {_format_inr(total_collected)} (balance snapshot: {_format_inr(outstanding)}) stands recorded on the unit ledger.",
            "The Allottee confirms physical inspection of civil finishing, electrical/plumbing fittings, doors/windows, and receipt of unit key set(s) in satisfactory condition.",
            "From the date of possession, ongoing society maintenance and utility meter charges shall be borne by the Allottee.",
        ]

    if schedule:
        tables.append(
            LegalDocSectionTable(
                title="Payment Schedule Summary",
                headers=["#", "Installment Milestone", "Trigger / Due", "%", "Amount (INR)"],
                rows=[
                    [
                        str(s.sequence_order),
                        s.label,
                        s.construction_stage_name
                        or (s.target_due_date.strftime("%d-%b-%Y") if s.target_due_date else f"Day {s.days_from_booking or 0}"),
                        f"{s.percentage:g}%",
                        _format_inr(s.amount_due),
                    ]
                    for s in schedule
                ],
            )
        )

    if payments:
        tables.append(
            LegalDocSectionTable(
                title="Recorded Payment Receipts",
                headers=["Receipt #", "Date", "Mode & Reference", "Amount (INR)"],
                rows=[
                    [
                        p.receipt_number,
                        p.payment_date.strftime("%d-%b-%Y"),
                        f"{p.payment_mode.upper().replace('_', '/')} {p.reference_number or ''}".strip(),
                        _format_inr(p.amount_received),
                    ]
                    for p in payments
                ],
            )
        )

    return LegalDocContent(
        doc_title=title,
        doc_subtitle=f"SPR INFRA HOMES · {title.upper()}",
        document_number=document_number,
        version=version,
        issue_date_str=issue_date.strftime("%d-%b-%Y"),
        project_name=project.name,
        project_code=project.code,
        project_address=project.plot_address,
        recipient_heading=recipient_heading,
        recipient_lines=recipient_lines,
        subject_line=subject_line,
        particulars=particulars,
        clauses=clauses,
        tables=tables,
        buyer_signatory=f"Allottee: {buyer.full_name}",
        builder_signatory="For SPR Infra Homes Pvt. Ltd. (Authorized Signatory)",
    )


class DocumentService:
    """Legal document generation (.docx & .pdf), readiness checks, and audit archive."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.units = UnitRepository(db)
        self.buyers = BuyerRepository(db)
        self.cost_sheets = UnitCostSheetRepository(db)
        self.schedules = UnitPaymentScheduleRepository(db)
        self.payments = BuyerPaymentRepository(db)
        self.documents = GeneratedDocumentRepository(db)

    @staticmethod
    def _require_document_access(user: User) -> None:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        RBACService.require_capability(user, "can_manage_collections")

    @staticmethod
    def _unit_total_cost(unit: Unit, sheet: UnitCostSheet | None) -> float:
        if sheet is not None:
            return round(sheet.total_payable, 2)
        base_price = round(unit.super_built_up_area_sqft * unit.rate_per_sqft, 2)
        return round(base_price + unit.plc_amount + unit.parking_charges, 2)

    def get_project_document_center(
        self, project_id: int, user: User
    ) -> ProjectDocumentCenterResponse:
        self._require_document_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        all_units = self.units.list_for_project(project_id)
        buyers_by_unit = {
            b.unit_id: b for b in self.buyers.list_for_project(project_id)
        }
        sheets_by_unit: dict[int, UnitCostSheet] = {}
        for cs in self.cost_sheets.list_for_project(project_id):
            if cs.unit_id not in sheets_by_unit:
                sheets_by_unit[cs.unit_id] = cs

        sched_units = {s.unit_id for s in self.schedules.list_for_project(project_id)}
        paid_by_unit: dict[int, float] = {}
        for p in self.payments.list_for_project(project_id):
            paid_by_unit[p.unit_id] = round(
                paid_by_unit.get(p.unit_id, 0.0) + p.amount_received, 2
            )

        unit_readiness: list[UnitDocumentReadinessResponse] = []
        for u in all_units:
            buyer = buyers_by_unit.get(u.id)
            sheet = sheets_by_unit.get(u.id)
            total_cost = self._unit_total_cost(u, sheet)
            collected = paid_by_unit.get(u.id, 0.0)
            unit_readiness.append(
                UnitDocumentReadinessResponse(
                    unit_id=u.id,
                    unit_number=u.unit_number,
                    floor_name=u.floor.name if u.floor else "",
                    unit_type=u.unit_type,
                    unit_status=UnitStatus(u.status),
                    has_buyer_kyc=buyer is not None,
                    buyer_name=buyer.full_name if buyer else u.buyer_name_ref,
                    has_cost_sheet=sheet is not None,
                    has_payment_schedule=u.id in sched_units,
                    total_unit_cost=total_cost,
                    total_collected=collected,
                    outstanding_balance=round(max(0.0, total_cost - collected), 2),
                )
            )

        docs = self.documents.list_for_project(project_id)
        return ProjectDocumentCenterResponse(
            project_id=project.id,
            project_name=project.name,
            project_code=project.code,
            units=unit_readiness,
            documents=[to_generated_document_response(d) for d in docs],
        )

    def generate_document(
        self,
        project_id: int,
        payload: LegalDocumentGenerateRequest,
        user: User,
        storage: StorageService,
    ) -> GeneratedDocument:
        self._require_document_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        unit = self.units.get_with_relations(payload.unit_id)
        if not unit or unit.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Unit not found for this project.",
            )

        buyer = self.buyers.get_by_unit_id(unit.id)
        if not buyer:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Readiness check failed: Register Buyer KYC for Unit {unit.unit_number} "
                    "in Buyer Collections before generating legal documents."
                ),
            )

        if payload.document_type != LegalDocumentType.BAYANA_PATRA:
            if unit.status not in BOOKED_OR_SOLD:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Readiness check failed: Unit {unit.unit_number} has status '{unit.status}'. "
                        "Allotment, BBA, Bank NOC, and Possession Letter require a Booked or Sold unit."
                    ),
                )
        elif unit.status == UnitStatus.AVAILABLE.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Readiness check failed: Place Unit {unit.unit_number} On Hold or Booked "
                    "before generating a Bayana Patra."
                ),
            )

        if payload.document_type == LegalDocumentType.BANK_NOC:
            if (
                not payload.bank_name
                or not payload.bank_name.strip()
                or not payload.bank_branch
                or not payload.bank_branch.strip()
                or not payload.loan_reference
                or not payload.loan_reference.strip()
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Readiness check failed: Bank Home Loan NOC requires Bank Name, Branch, and Loan Reference #.",
                )

        sheets = self.cost_sheets.list_for_unit(unit.id)
        latest_sheet = sheets[0] if sheets else None
        schedule = self.schedules.list_for_unit(unit.id)
        unit_payments = [
            p
            for p in self.payments.list_for_project(project_id)
            if p.unit_id == unit.id
        ]
        total_cost = self._unit_total_cost(unit, latest_sheet)
        total_collected = round(sum(p.amount_received for p in unit_payments), 2)
        outstanding = round(max(0.0, total_cost - total_collected), 2)

        if payload.document_type == LegalDocumentType.POSSESSION_LETTER and outstanding > 0:
            if not payload.override_balance_warning:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Possession Letter blocked: Unit {unit.unit_number} has an outstanding balance "
                        f"of ₹{outstanding:,.2f}. Settle dues first or request Owner balance override."
                    ),
                )
            if UserRole(user.role) not in {UserRole.OWNER, UserRole.PROJECT_OWNER}:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only Owner or Project Owner can override outstanding balance checks for Possession Letter.",
                )

        issue_date = payload.issue_date or date.today()
        version = (
            self.documents.max_version_for_unit_and_type(
                unit.id, payload.document_type.value
            )
            + 1
        )
        seq = self.documents.count_for_project(project_id) + 1
        document_number = f"DOC-{project.code}-{seq:04d}"

        content = build_legal_doc_content(
            doc_type=payload.document_type,
            document_number=document_number,
            version=version,
            issue_date=issue_date,
            project=project,
            unit=unit,
            buyer=buyer,
            cost_sheet=latest_sheet,
            schedule=schedule,
            payments=unit_payments,
            total_unit_cost=total_cost,
            total_collected=total_collected,
            bank_name=payload.bank_name.strip() if payload.bank_name else None,
            bank_branch=payload.bank_branch.strip() if payload.bank_branch else None,
            loan_reference=payload.loan_reference.strip()
            if payload.loan_reference
            else None,
            possession_date=payload.possession_date,
        )

        docx_bytes = render_legal_docx(content)
        pdf_bytes = build_legal_document_pdf(content)
        category = f"legal_docs_p{project_id}"
        docx_key = storage.save_bytes(
            category, f"{document_number}_v{version}.docx", docx_bytes
        )
        pdf_key = storage.save_bytes(
            category, f"{document_number}_v{version}.pdf", pdf_bytes
        )

        created = self.documents.create(
            GeneratedDocument(
                document_number=document_number,
                project_id=project_id,
                unit_id=unit.id,
                buyer_id=buyer.id,
                cost_sheet_id=latest_sheet.id if latest_sheet else None,
                document_type=payload.document_type.value,
                version=version,
                docx_storage_key=docx_key,
                pdf_storage_key=pdf_key,
                bank_name=payload.bank_name.strip() if payload.bank_name else None,
                bank_branch=payload.bank_branch.strip()
                if payload.bank_branch
                else None,
                loan_reference=payload.loan_reference.strip()
                if payload.loan_reference
                else None,
                issue_date=issue_date,
                possession_date=payload.possession_date,
                override_balance_warning=payload.override_balance_warning,
                outstanding_balance_snapshot=outstanding,
                generated_by_user_id=user.id,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )
        return self.documents.get_with_relations(created.id) or created

    def get_document_file(
        self,
        doc_id: int,
        file_format: Literal["docx", "pdf"],
        user: User,
        storage: StorageService,
    ) -> tuple[GeneratedDocument, bytes]:
        self._require_document_access(user)
        doc = self.documents.get_with_relations(doc_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Generated document not found.",
            )
        ProjectService._ensure_project_access(user, doc.project_id)
        key = doc.docx_storage_key if file_format == "docx" else doc.pdf_storage_key
        try:
            content = storage.read_bytes(key)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document file missing from storage.",
            ) from exc
        return doc, content

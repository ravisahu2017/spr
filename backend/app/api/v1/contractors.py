from datetime import date
from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.bulk_csv import BulkCsvImportResponse
from app.models.contractor import (
    ContractorBillCreateRequest,
    ContractorBillResponse,
    ContractorPaymentCreateRequest,
    ContractorPaymentResponse,
    ContractorWorkOrderCreateRequest,
    ContractorWorkOrderResponse,
    ProjectContractorBoardResponse,
    VendorContractorCreateRequest,
    VendorContractorResponse,
    VendorContractorUpdateRequest,
)
from app.services.bulk_csv_service import BulkCsvService
from app.services.contractor_service import (
    ContractorService,
    to_bill_response,
    to_payment_response,
    to_vendor_response,
    to_work_order_response,
)

router = APIRouter(prefix="/contractors", tags=["contractors"])


@router.get("/vendors", response_model=list[VendorContractorResponse])
def list_vendors(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[VendorContractorResponse]:
    """List contractors and material suppliers (Owner / Accounts & Sales)."""
    vendors = ContractorService(db).list_vendors(current_user)
    return [to_vendor_response(v) for v in vendors]


@router.post(
    "/vendors",
    response_model=VendorContractorResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_vendor(
    payload: VendorContractorCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorContractorResponse:
    """Register a new contractor or material supplier."""
    vendor = ContractorService(db).create_vendor(payload, current_user)
    return to_vendor_response(vendor)


@router.get("/vendors/export")
def export_contractors_csv(
    template_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download Contractors list as an Excel-compatible CSV."""
    content = BulkCsvService(db).export_contractors_csv(
        current_user, template_only=template_only
    )
    filename = "spr_contractors_template.csv" if template_only else "spr_contractors_list.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/vendors/import", response_model=BulkCsvImportResponse)
async def import_contractors_csv(
    file: UploadFile = File(...),
    update_existing: bool = Form(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BulkCsvImportResponse:
    """Bulk upload Contractors from CSV."""
    raw_bytes = await file.read()
    return BulkCsvService(db).import_contractors_csv(
        raw_bytes, update_existing=update_existing, user=current_user
    )


@router.patch("/vendors/{vendor_id}", response_model=VendorContractorResponse)
def update_vendor(
    vendor_id: int,
    payload: VendorContractorUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorContractorResponse:
    """Update contractor/supplier bank, tax, or active status."""
    vendor = ContractorService(db).update_vendor(vendor_id, payload, current_user)
    return to_vendor_response(vendor)


@router.get("/projects/{project_id}", response_model=ProjectContractorBoardResponse)
def get_project_contractor_board(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectContractorBoardResponse:
    """Fetch contractor ledger, work orders, milestone-linked bills, and payouts."""
    return ContractorService(db).get_project_contractor_board(project_id, current_user)


@router.post(
    "/projects/{project_id}/work-orders",
    response_model=ContractorWorkOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_work_order(
    project_id: int,
    payload: ContractorWorkOrderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContractorWorkOrderResponse:
    """Issue a contractor work order on a project."""
    wo = ContractorService(db).create_work_order(project_id, payload, current_user)
    return to_work_order_response(wo)


@router.post(
    "/projects/{project_id}/bills",
    response_model=ContractorBillResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_contractor_bill(
    project_id: int,
    payload: ContractorBillCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContractorBillResponse:
    """Create a milestone-linked bill, advance, or retention release."""
    bill = ContractorService(db).create_bill(project_id, payload, current_user)
    return to_bill_response(bill)


@router.get("/projects/{project_id}/bills/export")
def export_contractor_bills_csv(
    project_id: int,
    template_only: bool = Query(default=False),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download project Contractor Bills as an Excel-compatible CSV."""
    content = BulkCsvService(db).export_contractor_bills_csv(
        project_id,
        current_user,
        template_only=template_only,
        from_date=from_date,
        to_date=to_date,
    )
    filename = (
        f"spr_contractor_bills_template_p{project_id}.csv"
        if template_only
        else f"spr_contractor_bills_p{project_id}.csv"
    )
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/projects/{project_id}/ledger/export")
def export_project_contractor_ledger_csv(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download project Contractor Balances summary ledger as CSV."""
    content = BulkCsvService(db).export_project_contractor_ledger_summary_csv(
        project_id, current_user
    )
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="spr_contractor_balances_p{project_id}.csv"'
        },
    )


@router.get("/vendors/{vendor_id}/ledger/export")
def export_contractor_party_ledger_csv(
    vendor_id: int,
    project_id: int | None = Query(default=None),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download chronological statement ledger (with Opening & Running Balance) for a Contractor."""
    content, filename = BulkCsvService(db).export_party_ledger_csv(
        vendor_id=vendor_id,
        is_supplier=False,
        user=current_user,
        project_id=project_id,
        from_date=from_date,
        to_date=to_date,
    )
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/projects/{project_id}/bills/import", response_model=BulkCsvImportResponse)
async def import_contractor_bills_csv(
    project_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BulkCsvImportResponse:
    """Bulk upload project Contractor Bills from CSV."""
    raw_bytes = await file.read()
    return BulkCsvService(db).import_contractor_bills_csv(
        project_id, raw_bytes, user=current_user
    )


@router.post("/bills/{bill_id}/approve", response_model=ContractorBillResponse)
def approve_contractor_bill(
    bill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContractorBillResponse:
    """Approve a contractor bill after verifying linked milestone completion (Owner only)."""
    bill = ContractorService(db).approve_bill(bill_id, current_user)
    return to_bill_response(bill)


@router.post("/bills/{bill_id}/reject", response_model=ContractorBillResponse)
def reject_contractor_bill(
    bill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContractorBillResponse:
    """Reject a pending contractor bill (Owner only)."""
    bill = ContractorService(db).reject_bill(bill_id, current_user)
    return to_bill_response(bill)


@router.post(
    "/projects/{project_id}/payments",
    response_model=ContractorPaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_contractor_payment(
    project_id: int,
    payload: ContractorPaymentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContractorPaymentResponse:
    """Record a payment disbursement against an approved contractor bill."""
    payment = ContractorService(db).record_payment(project_id, payload, current_user)
    return to_payment_response(payment)

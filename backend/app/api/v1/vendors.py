from datetime import date
from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.bulk_csv import BulkCsvImportResponse
from app.models.contractor import VendorContractorResponse
from app.models.vendor import (
    ProjectVendorBoardResponse,
    SupplierCreateRequest,
    SupplierUpdateRequest,
    VendorBillCreateRequest,
    VendorBillResponse,
    VendorPaymentCreateRequest,
    VendorPaymentResponse,
)
from app.services.bulk_csv_service import BulkCsvService
from app.services.contractor_service import to_vendor_response
from app.services.vendor_service import (
    VendorService,
    to_vendor_bill_response,
    to_vendor_payment_response,
)

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("", response_model=list[VendorContractorResponse])
def list_suppliers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[VendorContractorResponse]:
    """List material suppliers in the dedicated Vendors directory."""
    suppliers = VendorService(db).list_suppliers(current_user)
    return [to_vendor_response(v) for v in suppliers]


@router.post(
    "",
    response_model=VendorContractorResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_supplier(
    payload: SupplierCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorContractorResponse:
    """Register a new material supplier (Owner / Accounts & Sales)."""
    supplier = VendorService(db).create_supplier(payload, current_user)
    return to_vendor_response(supplier)


@router.get("/suppliers/export")
def export_suppliers_csv(
    template_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download Material Suppliers list as an Excel-compatible CSV."""
    content = BulkCsvService(db).export_suppliers_csv(
        current_user, template_only=template_only
    )
    filename = "spr_suppliers_template.csv" if template_only else "spr_suppliers_list.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/suppliers/import", response_model=BulkCsvImportResponse)
async def import_suppliers_csv(
    file: UploadFile = File(...),
    update_existing: bool = Form(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BulkCsvImportResponse:
    """Bulk upload Material Suppliers from CSV."""
    raw_bytes = await file.read()
    return BulkCsvService(db).import_suppliers_csv(
        raw_bytes, update_existing=update_existing, user=current_user
    )


@router.patch("/{vendor_id}", response_model=VendorContractorResponse)
def update_supplier(
    vendor_id: int,
    payload: SupplierUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorContractorResponse:
    """Update supplier bank, tax, credit terms, or active status."""
    supplier = VendorService(db).update_supplier(vendor_id, payload, current_user)
    return to_vendor_response(supplier)


@router.get("/projects/{project_id}", response_model=ProjectVendorBoardResponse)
def get_project_vendor_board(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectVendorBoardResponse:
    """Fetch procurement-to-pay ledger, POs, GRNs, 3-way matched bills, and payouts."""
    return VendorService(db).get_project_vendor_board(project_id, current_user)


@router.post(
    "/projects/{project_id}/bills",
    response_model=VendorBillResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_vendor_bill(
    project_id: int,
    payload: VendorBillCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorBillResponse:
    """Log a 3-way matched vendor invoice (PO + Verified GRNs) or PO advance request."""
    bill = VendorService(db).create_bill(project_id, payload, current_user)
    return to_vendor_bill_response(bill)


@router.get("/projects/{project_id}/bills/export")
def export_vendor_bills_csv(
    project_id: int,
    template_only: bool = Query(default=False),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download project Material Supplier Bills as an Excel-compatible CSV."""
    content = BulkCsvService(db).export_vendor_bills_csv(
        project_id,
        current_user,
        template_only=template_only,
        from_date=from_date,
        to_date=to_date,
    )
    filename = (
        f"spr_supplier_bills_template_p{project_id}.csv"
        if template_only
        else f"spr_supplier_bills_p{project_id}.csv"
    )
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/projects/{project_id}/ledger/export")
def export_project_vendor_ledger_csv(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download project Supplier Balances summary ledger as CSV."""
    content = BulkCsvService(db).export_project_vendor_ledger_summary_csv(
        project_id, current_user
    )
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="spr_supplier_balances_p{project_id}.csv"'
        },
    )


@router.get("/{vendor_id}/ledger/export")
def export_supplier_party_ledger_csv(
    vendor_id: int,
    project_id: int | None = Query(default=None),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download chronological statement ledger (with Opening & Running Balance) for a Material Supplier."""
    content, filename = BulkCsvService(db).export_party_ledger_csv(
        vendor_id=vendor_id,
        is_supplier=True,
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
async def import_vendor_bills_csv(
    project_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BulkCsvImportResponse:
    """Bulk upload project Material Supplier Bills from CSV."""
    raw_bytes = await file.read()
    return BulkCsvService(db).import_vendor_bills_csv(
        project_id, raw_bytes, user=current_user
    )


@router.post("/bills/{bill_id}/approve", response_model=VendorBillResponse)
def approve_vendor_bill(
    bill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorBillResponse:
    """Owner approval for a pending vendor bill or PO advance."""
    bill = VendorService(db).approve_bill(bill_id, current_user)
    return to_vendor_bill_response(bill)


@router.post("/bills/{bill_id}/reject", response_model=VendorBillResponse)
def reject_vendor_bill(
    bill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorBillResponse:
    """Owner rejection for a pending vendor bill or PO advance."""
    bill = VendorService(db).reject_bill(bill_id, current_user)
    return to_vendor_bill_response(bill)


@router.post(
    "/projects/{project_id}/payments",
    response_model=VendorPaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_vendor_payment(
    project_id: int,
    payload: VendorPaymentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VendorPaymentResponse:
    """Record a split-mode disbursement against an approved vendor bill."""
    payment = VendorService(db).record_payment(project_id, payload, current_user)
    return to_vendor_payment_response(payment)

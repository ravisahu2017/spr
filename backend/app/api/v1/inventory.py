from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.models.bulk_csv import BulkCsvImportResponse
from app.models.inventory import (
    BOQBudgetUpsertRequest,
    GoodsReceiptNoteResponse,
    GRNApproveAndRaiseBillRequest,
    GRNApproveAndRaiseBillResponse,
    GRNVerifyRequest,
    MaterialConsumptionCreateRequest,
    MaterialConsumptionResponse,
    MaterialCreateRequest,
    MaterialResponse,
    MaterialUpdateRequest,
    ProjectInventoryBoardResponse,
    PurchaseOrderCreateRequest,
    PurchaseOrderResponse,
)
from app.services.bulk_csv_service import BulkCsvService
from app.services.inventory_service import (
    InventoryService,
    to_consumption_response,
    to_grn_response,
    to_material_response,
    to_po_response,
)
from app.services.storage_service import StorageService, get_storage_service

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("/materials", response_model=list[MaterialResponse])
def list_materials(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MaterialResponse]:
    """List standardized construction materials catalog."""
    materials = InventoryService(db).list_materials(
        include_inactive=include_inactive, user=current_user
    )
    include_rates = UserRole(current_user.role) != UserRole.SITE_ENGINEER
    return [to_material_response(m, include_rates=include_rates) for m in materials]


@router.get("/materials/export")
def export_materials_csv(
    template_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download Materials List as an Excel-compatible CSV (Owner only)."""
    content = BulkCsvService(db).export_materials_csv(
        current_user, template_only=template_only
    )
    filename = "spr_materials_template.csv" if template_only else "spr_materials_list.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/materials/import", response_model=BulkCsvImportResponse)
async def import_materials_csv(
    file: UploadFile = File(...),
    update_existing: bool = Form(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BulkCsvImportResponse:
    """Bulk upload Materials from CSV (Owner only)."""
    raw_bytes = await file.read()
    return BulkCsvService(db).import_materials_csv(
        raw_bytes, update_existing=update_existing, user=current_user
    )


@router.post("/materials", response_model=MaterialResponse, status_code=status.HTTP_201_CREATED)
def create_material(
    payload: MaterialCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MaterialResponse:
    """Add a material to the standardized catalog (Owner / Accounts & Sales)."""
    material = InventoryService(db).create_material(payload, current_user)
    include_rates = UserRole(current_user.role) != UserRole.SITE_ENGINEER
    return to_material_response(material, include_rates=include_rates)


@router.patch("/materials/{material_id}", response_model=MaterialResponse)
def update_material(
    material_id: int,
    payload: MaterialUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MaterialResponse:
    """Edit or deactivate a material in the standardized catalog (Owner only)."""
    material = InventoryService(db).update_material(material_id, payload, current_user)
    include_rates = UserRole(current_user.role) != UserRole.SITE_ENGINEER
    return to_material_response(material, include_rates=include_rates)


@router.delete("/materials/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material(
    material_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Safely delete an unreferenced material from the catalog (Owner only)."""
    InventoryService(db).delete_material(material_id, current_user)


@router.get("/projects/{project_id}", response_model=ProjectInventoryBoardResponse)
def get_project_inventory_board(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectInventoryBoardResponse:
    """Fetch BOQ vs actuals, live site stock, POs, GRNs, and consumption entries."""
    return InventoryService(db).get_project_inventory_board(project_id, current_user)


@router.put("/projects/{project_id}/boq", status_code=status.HTTP_200_OK)
def upsert_boq_budget(
    project_id: int,
    payload: BOQBudgetUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Set or update project BOQ budget for a material (Owner / Accounts & Sales)."""
    boq = InventoryService(db).upsert_boq_budget(project_id, payload, current_user)
    return {
        "id": boq.id,
        "project_id": boq.project_id,
        "material_id": boq.material_id,
        "estimated_quantity": boq.estimated_quantity,
        "low_stock_threshold": boq.low_stock_threshold,
    }


@router.post(
    "/projects/{project_id}/pos",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_purchase_order(
    project_id: int,
    payload: PurchaseOrderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PurchaseOrderResponse:
    """Raise a supplier Purchase Order (Owner / Accounts & Sales)."""
    po = InventoryService(db).create_purchase_order(project_id, payload, current_user)
    include_rates = UserRole(current_user.role) != UserRole.SITE_ENGINEER
    return to_po_response(po, include_rates)


@router.post(
    "/projects/{project_id}/grns",
    response_model=GoodsReceiptNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def record_grn(
    project_id: int,
    material_id: int = Form(...),
    received_quantity: float = Form(...),
    challan_number: str = Form(...),
    vehicle_number: str | None = Form(default=None),
    purchase_order_id: int | None = Form(default=None),
    notes: str | None = Form(default=None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> GoodsReceiptNoteResponse:
    """Record a gate receipt note (GRN) with mandatory challan/weighbridge photo."""
    photo_bytes = await file.read()
    grn = InventoryService(db).record_grn(
        project_id=project_id,
        material_id=material_id,
        received_quantity=received_quantity,
        challan_number=challan_number,
        vehicle_number=vehicle_number,
        purchase_order_id=purchase_order_id,
        notes=notes,
        filename=file.filename or "challan.jpg",
        content_type=file.content_type or "application/octet-stream",
        photo_bytes=photo_bytes,
        user=current_user,
        storage=storage,
    )
    return to_grn_response(grn)


@router.post("/grns/{grn_id}/verify", response_model=GoodsReceiptNoteResponse)
def verify_grn(
    grn_id: int,
    payload: GRNVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GoodsReceiptNoteResponse:
    """Verify or flag a gate receipt note (Owner / Accounts & Sales)."""
    grn = InventoryService(db).verify_grn(grn_id, payload, current_user)
    return to_grn_response(grn)


@router.post(
    "/grns/{grn_id}/approve-and-raise-bill",
    response_model=GRNApproveAndRaiseBillResponse,
    status_code=status.HTTP_201_CREATED,
)
def approve_grn_and_raise_bill(
    grn_id: int,
    payload: GRNApproveAndRaiseBillRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GRNApproveAndRaiseBillResponse:
    """Atomically verify a PO-linked GRN and create its 3-way matched Supplier Bill."""
    return InventoryService(db).approve_grn_and_raise_bill(
        grn_id, payload, current_user
    )


@router.get("/grns/{grn_id}/photo")
def get_grn_challan_photo(
    grn_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> Response:
    """Serve authenticated GRN delivery challan / weighbridge slip photo."""
    grn, content = InventoryService(db).get_grn_photo_bytes(
        grn_id, current_user, storage
    )
    return Response(
        content=content,
        media_type=grn.challan_photo_content_type,
        headers={"Cache-Control": "private, max-age=300"},
    )


@router.post(
    "/projects/{project_id}/consumptions",
    response_model=MaterialConsumptionResponse,
    status_code=status.HTTP_201_CREATED,
)
def log_material_consumption(
    project_id: int,
    payload: MaterialConsumptionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MaterialConsumptionResponse:
    """Log daily material consumption against live site stock (Site Engineer / Owner)."""
    item = InventoryService(db).log_consumption(project_id, payload, current_user)
    return to_consumption_response(item)

from datetime import date, datetime
from pydantic import BaseModel, Field, model_validator

from app.db.models.goods_receipt_note import GRNVerificationStatus
from app.db.models.purchase_order import POStatus


class MaterialCreateRequest(BaseModel):
    """Payload to register a new material in the standardized catalog."""

    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=60)
    unit: str = Field(min_length=1, max_length=24)
    default_reorder_level: float = Field(default=0.0, ge=0)
    reference_unit_price: float | None = Field(default=None, ge=0)


class MaterialUpdateRequest(BaseModel):
    """Owner payload to edit or deactivate a material in the catalog."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    unit: str | None = Field(default=None, min_length=1, max_length=24)
    default_reorder_level: float | None = Field(default=None, ge=0)
    reference_unit_price: float | None = Field(default=None, ge=0)
    is_active: bool | None = None


class MaterialResponse(BaseModel):
    """Serialized construction material catalog entry."""

    id: int
    code: str
    name: str
    category: str
    unit: str
    default_reorder_level: float
    reference_unit_price: float | None = None
    is_active: bool


class BOQBudgetUpsertRequest(BaseModel):
    """Create or update project-level BOQ estimated budget for a material."""

    material_id: int
    estimated_quantity: float = Field(ge=0)
    estimated_unit_rate: float = Field(default=0.0, ge=0)
    low_stock_threshold: float = Field(default=0.0, ge=0)
    notes: str | None = Field(default=None, max_length=255)


class PurchaseOrderItemCreateRequest(BaseModel):
    """Single material line item inside a Purchase Order creation request."""

    material_id: int
    ordered_quantity: float = Field(gt=0)
    unit_rate: float = Field(default=0.0, ge=0)


class PurchaseOrderCreateRequest(BaseModel):
    """Payload for Accounts/Owner to raise a single- or multi-item supplier Purchase Order."""

    vendor_id: int
    items: list[PurchaseOrderItemCreateRequest] = Field(default_factory=list)
    material_id: int | None = None
    ordered_quantity: float | None = Field(default=None, gt=0)
    unit_rate: float = Field(default=0.0, ge=0)
    expected_delivery_date: date | None = None
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _normalize_and_validate_items(self) -> "PurchaseOrderCreateRequest":
        if not self.items:
            if self.material_id is None or self.ordered_quantity is None:
                raise ValueError(
                    "Provide at least one PO line item (items[] or material_id and ordered_quantity)."
                )
            self.items = [
                PurchaseOrderItemCreateRequest(
                    material_id=self.material_id,
                    ordered_quantity=self.ordered_quantity,
                    unit_rate=self.unit_rate,
                )
            ]
        seen_materials: set[int] = set()
        for item in self.items:
            if item.material_id in seen_materials:
                raise ValueError(
                    "Duplicate material in Purchase Order line items. Combine quantities onto a single line."
                )
            seen_materials.add(item.material_id)

        self.material_id = self.items[0].material_id
        self.ordered_quantity = round(sum(i.ordered_quantity for i in self.items), 3)
        self.unit_rate = self.items[0].unit_rate
        return self


class PurchaseOrderItemResponse(BaseModel):
    """Serialized line item inside a Purchase Order (rates hidden from Site Engineers)."""

    id: int
    material_id: int
    material_name: str
    material_unit: str
    ordered_quantity: float
    received_quantity: float = 0.0
    unit_rate: float | None = None
    line_total: float | None = None


class PurchaseOrderResponse(BaseModel):
    """Serialized Purchase Order (unit_rate & totals hidden from Site Engineers)."""

    id: int
    po_number: str
    project_id: int
    material_id: int
    material_name: str
    material_unit: str
    vendor_id: int | None = None
    vendor_name: str
    ordered_quantity: float
    unit_rate: float | None = None
    total_amount: float | None = None
    items: list[PurchaseOrderItemResponse] = Field(default_factory=list)
    expected_delivery_date: date | None = None
    status: POStatus
    created_by_name: str
    notes: str | None = None
    created_at: datetime


class GoodsReceiptNoteResponse(BaseModel):
    """Serialized Gate Receipt Note with challan/weighbridge slip photo URL."""

    id: int
    grn_number: str
    project_id: int
    purchase_order_id: int | None = None
    po_number: str | None = None
    material_id: int
    material_name: str
    material_unit: str
    received_quantity: float
    challan_number: str
    vehicle_number: str | None = None
    challan_photo_url: str
    received_by_name: str
    received_at: datetime
    verification_status: GRNVerificationStatus
    verified_at: datetime | None = None
    notes: str | None = None


class GRNVerifyRequest(BaseModel):
    """Accounts & Sales verification action for a gate receipt."""

    verification_status: GRNVerificationStatus
    notes: str | None = Field(default=None, max_length=1000)


class GRNApproveAndRaiseBillRequest(BaseModel):
    """Owner-only atomic request to verify a PO-linked GRN and raise a 3-way matched Supplier Bill."""

    vendor_invoice_number: str = Field(min_length=2, max_length=60)
    bill_date: date
    due_date: date | None = None
    base_amount: float = Field(gt=0)
    gst_amount: float = Field(default=0.0, ge=0)
    tds_deducted: float = Field(default=0.0, ge=0)
    debit_note_amount: float = Field(default=0.0, ge=0)
    advance_adjusted: float = Field(default=0.0, ge=0)
    approve_bill_immediately: bool = True
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _validate_invoice_number(self) -> "GRNApproveAndRaiseBillRequest":
        cleaned = self.vendor_invoice_number.strip()
        if len(cleaned) < 2:
            raise ValueError(
                "Supplier invoice / challan number must be at least 2 characters."
            )
        self.vendor_invoice_number = cleaned
        return self


class GRNApproveAndRaiseBillResponse(BaseModel):
    """Result of atomic Owner GRN verification + 3-way matched Supplier Bill creation."""

    grn: GoodsReceiptNoteResponse
    bill_id: int
    bill_number: str
    bill_status: str
    net_payable: float


class MaterialConsumptionCreateRequest(BaseModel):
    """Daily on-site material usage entry logged by Site Engineer."""

    material_id: int
    floor_id: int | None = None
    consumption_date: date
    quantity_consumed: float = Field(gt=0)
    purpose_notes: str | None = Field(default=None, max_length=1000)


class MaterialConsumptionResponse(BaseModel):
    """Serialized daily site material consumption record."""

    id: int
    project_id: int
    floor_id: int | None = None
    floor_name: str | None = None
    material_id: int
    material_name: str
    material_unit: str
    consumption_date: date
    quantity_consumed: float
    logged_by_name: str
    purpose_notes: str | None = None
    created_at: datetime


class LiveStockItemResponse(BaseModel):
    """Aggregated BOQ Estimated vs Actual + Live Stock row per material."""

    material_id: int
    material_code: str
    material_name: str
    category: str
    unit: str
    boq_estimated_qty: float
    estimated_budget_amount: float | None = None
    total_ordered_qty: float
    total_grn_qty: float
    total_consumed_qty: float
    live_stock_qty: float
    low_stock_threshold: float
    is_low_stock: bool
    is_boq_overrun: bool
    boq_variance_qty: float


class ProjectInventoryBoardResponse(BaseModel):
    """Complete anti-pilferage inventory dashboard for a project."""

    project_id: int
    project_name: str
    project_code: str
    total_materials_tracked: int
    low_stock_alerts_count: int
    boq_overrun_alerts_count: int
    pending_grns_count: int
    stock_items: list[LiveStockItemResponse] = Field(default_factory=list)
    purchase_orders: list[PurchaseOrderResponse] = Field(default_factory=list)
    grns: list[GoodsReceiptNoteResponse] = Field(default_factory=list)
    recent_consumptions: list[MaterialConsumptionResponse] = Field(default_factory=list)

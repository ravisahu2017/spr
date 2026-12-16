from datetime import date, datetime
from pydantic import BaseModel, Field

from app.db.models.goods_receipt_note import GRNVerificationStatus
from app.db.models.purchase_order import POStatus


class MaterialCreateRequest(BaseModel):
    """Payload to register a new material in the standardized catalog."""

    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=60)
    unit: str = Field(min_length=1, max_length=24)
    default_reorder_level: float = Field(default=0.0, ge=0)


class MaterialUpdateRequest(BaseModel):
    """Owner payload to edit or deactivate a material in the catalog."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    unit: str | None = Field(default=None, min_length=1, max_length=24)
    default_reorder_level: float | None = Field(default=None, ge=0)
    is_active: bool | None = None


class MaterialResponse(BaseModel):
    """Serialized construction material catalog entry."""

    id: int
    code: str
    name: str
    category: str
    unit: str
    default_reorder_level: float
    is_active: bool


class BOQBudgetUpsertRequest(BaseModel):
    """Create or update project-level BOQ estimated budget for a material."""

    material_id: int
    estimated_quantity: float = Field(ge=0)
    estimated_unit_rate: float = Field(default=0.0, ge=0)
    low_stock_threshold: float = Field(default=0.0, ge=0)
    notes: str | None = Field(default=None, max_length=255)


class PurchaseOrderCreateRequest(BaseModel):
    """Payload for Accounts/Owner to raise a supplier Purchase Order."""

    material_id: int
    vendor_id: int
    ordered_quantity: float = Field(gt=0)
    unit_rate: float = Field(default=0.0, ge=0)
    expected_delivery_date: date | None = None
    notes: str | None = Field(default=None, max_length=1000)


class PurchaseOrderResponse(BaseModel):
    """Serialized Purchase Order (unit_rate hidden from Site Engineers)."""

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

from datetime import date, datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.boq_budget import BOQBudget
from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.models.master_option import MasterCategory
from app.db.models.material import Material
from app.db.models.material_consumption import MaterialConsumption
from app.db.models.purchase_order import POStatus, PurchaseOrder
from app.db.models.purchase_order_item import PurchaseOrderItem
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBill, VendorBillStatus, VendorBillType
from app.db.models.vendor_bill_grn import VendorBillGrn
from app.db.models.vendor_contractor import VendorType
from app.db.repositories.boq_budget_repository import BOQBudgetRepository
from app.db.repositories.building_floor_repository import BuildingFloorRepository
from app.db.repositories.goods_receipt_note_repository import GoodsReceiptNoteRepository
from app.db.repositories.material_consumption_repository import MaterialConsumptionRepository
from app.db.repositories.material_repository import MaterialRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.purchase_order_repository import PurchaseOrderRepository
from app.db.repositories.vendor_bill_repository import VendorBillRepository
from app.db.repositories.vendor_contractor_repository import VendorContractorRepository
from app.db.seed_data import STANDARD_MATERIALS_CATALOG
from app.models.inventory import (
    BOQBudgetUpsertRequest,
    GoodsReceiptNoteResponse,
    GRNApproveAndRaiseBillRequest,
    GRNApproveAndRaiseBillResponse,
    GRNVerifyRequest,
    LiveStockItemResponse,
    MaterialConsumptionCreateRequest,
    MaterialConsumptionResponse,
    MaterialCreateRequest,
    MaterialResponse,
    MaterialUpdateRequest,
    ProjectInventoryBoardResponse,
    PurchaseOrderCreateRequest,
    PurchaseOrderItemResponse,
    PurchaseOrderResponse,
)
from app.services.master_service import MasterService
from app.services.notification_service import NotificationService
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService
from app.services.storage_service import StorageService

ALLOWED_CHALLAN_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_CHALLAN_BYTES = 10 * 1024 * 1024


def to_material_response(
    material: Material, include_rates: bool = True
) -> MaterialResponse:
    return MaterialResponse(
        id=material.id,
        code=material.code,
        name=material.name,
        category=material.category,
        unit=material.unit,
        default_reorder_level=material.default_reorder_level,
        reference_unit_price=(
            material.reference_unit_price if include_rates else None
        ),
        is_active=material.is_active,
    )


def _po_effective_items(
    po: PurchaseOrder,
) -> list[tuple[int, int, float, float, Material | None]]:
    """Return `(item_id, material_id, ordered_quantity, unit_rate, material)` rows for a PO."""
    if po.items:
        return [
            (
                item.id,
                item.material_id,
                float(item.ordered_quantity),
                float(item.unit_rate),
                item.material,
            )
            for item in po.items
        ]
    return [
        (
            po.id or 0,
            po.material_id,
            float(po.ordered_quantity),
            float(po.unit_rate),
            po.material,
        )
    ]


def _po_material_rate(po: PurchaseOrder, material_id: int) -> float:
    """Resolve the ordered PO unit rate for a specific material line."""
    for _, mat_id, _, unit_rate, _ in _po_effective_items(po):
        if mat_id == material_id:
            return unit_rate
    return float(po.unit_rate)


def to_po_response(
    po: PurchaseOrder,
    include_rates: bool,
    received_by_material: dict[int, float] | None = None,
) -> PurchaseOrderResponse:
    rec_map = received_by_material or {}
    raw_items = _po_effective_items(po)
    item_responses: list[PurchaseOrderItemResponse] = []
    total_qty = 0.0
    total_val = 0.0

    for item_id, mat_id, qty, rate, mat in raw_items:
        total_qty = round(total_qty + qty, 3)
        total_val = round(total_val + qty * rate, 2)
        item_responses.append(
            PurchaseOrderItemResponse(
                id=item_id,
                material_id=mat_id,
                material_name=mat.name if mat else "",
                material_unit=mat.unit if mat else "",
                ordered_quantity=qty,
                received_quantity=round(float(rec_map.get(mat_id, 0.0)), 3),
                unit_rate=rate if include_rates else None,
                line_total=round(qty * rate, 2) if include_rates else None,
            )
        )

    first_item = item_responses[0] if item_responses else None
    summary_name = (
        first_item.material_name
        if first_item
        else (po.material.name if po.material else "")
    )
    if len(item_responses) > 1 and summary_name:
        summary_name = f"{summary_name} (+{len(item_responses) - 1} more)"

    return PurchaseOrderResponse(
        id=po.id,
        po_number=po.po_number,
        project_id=po.project_id,
        material_id=first_item.material_id if first_item else po.material_id,
        material_name=summary_name,
        material_unit=(
            first_item.material_unit
            if first_item
            else (po.material.unit if po.material else "")
        ),
        vendor_id=po.vendor_id,
        vendor_name=po.vendor.name if po.vendor else po.vendor_name,
        ordered_quantity=total_qty if item_responses else po.ordered_quantity,
        unit_rate=(
            first_item.unit_rate
            if (include_rates and first_item)
            else (po.unit_rate if include_rates else None)
        ),
        total_amount=total_val if include_rates else None,
        items=item_responses,
        expected_delivery_date=po.expected_delivery_date,
        status=POStatus(po.status),
        created_by_name=po.created_by.full_name if po.created_by else "Staff",
        notes=po.notes,
        created_at=po.created_at,
    )


def to_grn_response(grn: GoodsReceiptNote) -> GoodsReceiptNoteResponse:
    return GoodsReceiptNoteResponse(
        id=grn.id,
        grn_number=grn.grn_number,
        project_id=grn.project_id,
        purchase_order_id=grn.purchase_order_id,
        po_number=grn.purchase_order.po_number if grn.purchase_order else None,
        material_id=grn.material_id,
        material_name=grn.material.name if grn.material else "",
        material_unit=grn.material.unit if grn.material else "",
        received_quantity=grn.received_quantity,
        challan_number=grn.challan_number,
        vehicle_number=grn.vehicle_number,
        challan_photo_url=f"{settings.API_V1_PREFIX}/inventory/grns/{grn.id}/photo",
        received_by_name=grn.received_by.full_name if grn.received_by else "Staff",
        received_at=grn.received_at,
        verification_status=GRNVerificationStatus(grn.verification_status),
        verified_at=grn.verified_at,
        notes=grn.notes,
    )


def to_consumption_response(item: MaterialConsumption) -> MaterialConsumptionResponse:
    return MaterialConsumptionResponse(
        id=item.id,
        project_id=item.project_id,
        floor_id=item.floor_id,
        floor_name=item.floor.name if item.floor else None,
        material_id=item.material_id,
        material_name=item.material.name if item.material else "",
        material_unit=item.material.unit if item.material else "",
        consumption_date=item.consumption_date,
        quantity_consumed=item.quantity_consumed,
        logged_by_name=item.logged_by.full_name if item.logged_by else "Staff",
        purpose_notes=item.purpose_notes,
        created_at=item.created_at,
    )


class InventoryService:
    """Business logic for Material Master, BOQ budgets, and 3-step stock ledger."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.floors = BuildingFloorRepository(db)
        self.materials = MaterialRepository(db)
        self.boqs = BOQBudgetRepository(db)
        self.pos = PurchaseOrderRepository(db)
        self.grns = GoodsReceiptNoteRepository(db)
        self.consumptions = MaterialConsumptionRepository(db)
        self.vendors = VendorContractorRepository(db)
        self.vendor_bills = VendorBillRepository(db)

    def ensure_default_materials(self) -> list[Material]:
        """Idempotently populate standardized construction materials catalog."""
        existing = self.materials.list_active()
        if existing:
            return existing

        for item in STANDARD_MATERIALS_CATALOG:
            code = str(item["code"])
            if not self.materials.get_by_code(code):
                self.materials.create(
                    Material(
                        code=code,
                        name=str(item["name"]),
                        category=str(item.get("category", "General")),
                        unit=str(item["unit"]),
                        default_reorder_level=float(item["reorder_level"]),
                        is_active=True,
                    )
                )
        return self.materials.list_active()

    def list_materials(
        self, include_inactive: bool = False, user: User | None = None
    ) -> list[Material]:
        if include_inactive:
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only Owner can view inactive materials.",
                )
            RBACService.require_roles(user, (UserRole.OWNER,))
        materials = self.ensure_default_materials()
        if include_inactive:
            return self.materials.list_all()
        return materials

    def create_material(self, payload: MaterialCreateRequest, user: User) -> Material:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        code = payload.code.strip().upper()
        if self.materials.get_by_code(code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Material code '{code}' already exists.",
            )
        masters = MasterService(self.db)
        category = masters.validate_active_code(
            MasterCategory.MATERIAL_CATEGORY, payload.category
        )
        unit = masters.validate_active_code(
            MasterCategory.MATERIAL_UNIT, payload.unit
        )
        return self.materials.create(
            Material(
                code=code,
                name=payload.name.strip(),
                category=category,
                unit=unit,
                default_reorder_level=payload.default_reorder_level,
                reference_unit_price=payload.reference_unit_price,
                is_active=True,
            )
        )

    def update_material(
        self, material_id: int, payload: MaterialUpdateRequest, user: User
    ) -> Material:
        RBACService.require_roles(user, (UserRole.OWNER,))
        material = self.materials.get(material_id)
        if not material:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Material not found."
            )
        updates: dict[str, object] = {}
        if payload.name is not None:
            cleaned_name = payload.name.strip()
            existing = self.materials.get_by_name(cleaned_name)
            if existing and existing.id != material.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Material '{cleaned_name}' already exists.",
                )
            updates["name"] = cleaned_name
        masters = MasterService(self.db)
        if payload.category is not None:
            updates["category"] = masters.validate_active_code(
                MasterCategory.MATERIAL_CATEGORY, payload.category
            )
        if payload.unit is not None:
            updates["unit"] = masters.validate_active_code(
                MasterCategory.MATERIAL_UNIT, payload.unit
            )
        if payload.default_reorder_level is not None:
            updates["default_reorder_level"] = payload.default_reorder_level
        if "reference_unit_price" in payload.model_fields_set:
            updates["reference_unit_price"] = payload.reference_unit_price
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active
        return self.materials.update(material, updates)

    def delete_material(self, material_id: int, user: User) -> None:
        RBACService.require_roles(user, (UserRole.OWNER,))
        material = self.materials.get(material_id)
        if not material:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Material not found."
            )
        refs = self.materials.count_references(material.id)
        if refs > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Material '{material.name}' is referenced by {refs} BOQ, PO, GRN, or "
                    "consumption record(s). Deactivate it instead of deleting."
                ),
            )
        self.materials.delete(material)

    def upsert_boq_budget(
        self, project_id: int, payload: BOQBudgetUpsertRequest, user: User
    ) -> BOQBudget:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        ProjectService._ensure_project_access(user, project_id)
        if not self.projects.get(project_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        material = self.materials.get(payload.material_id)
        if not material:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")

        threshold = (
            payload.low_stock_threshold
            if payload.low_stock_threshold > 0
            else material.default_reorder_level
        )
        existing = self.boqs.get_by_project_and_material(project_id, payload.material_id)
        if existing:
            return self.boqs.update(
                existing,
                {
                    "estimated_quantity": payload.estimated_quantity,
                    "estimated_unit_rate": payload.estimated_unit_rate,
                    "low_stock_threshold": threshold,
                    "notes": payload.notes.strip() if payload.notes else None,
                },
            )
        return self.boqs.create(
            BOQBudget(
                project_id=project_id,
                material_id=payload.material_id,
                estimated_quantity=payload.estimated_quantity,
                estimated_unit_rate=payload.estimated_unit_rate,
                low_stock_threshold=threshold,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )

    def create_purchase_order(
        self, project_id: int, payload: PurchaseOrderCreateRequest, user: User
    ) -> PurchaseOrder:
        RBACService.require_capability(user, "can_manage_pos")
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        for item in payload.items:
            if not self.materials.get(item.material_id):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Material #{item.material_id} not found.",
                )

        vendor = self.vendors.get(payload.vendor_id)
        if not vendor:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor not found.")
        if vendor.vendor_type != VendorType.MATERIAL_SUPPLIER.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Purchase Orders can only be issued to active Material Suppliers from the Vendors directory.",
            )
        if not vendor.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Vendor '{vendor.name}' is inactive and cannot receive new Purchase Orders.",
            )

        first_item = payload.items[0]
        total_qty = round(sum(i.ordered_quantity for i in payload.items), 3)
        seq = self.pos.count_for_project(project_id) + 1
        po_number = f"PO-{project.code}-{seq:04d}"
        po_model = PurchaseOrder(
            po_number=po_number,
            project_id=project_id,
            material_id=first_item.material_id,
            vendor_id=vendor.id,
            vendor_name=vendor.name,
            ordered_quantity=total_qty,
            unit_rate=first_item.unit_rate,
            expected_delivery_date=payload.expected_delivery_date,
            status=POStatus.ORDERED.value,
            created_by_user_id=user.id,
            notes=payload.notes.strip() if payload.notes else None,
        )
        po_model.items = [
            PurchaseOrderItem(
                material_id=item.material_id,
                ordered_quantity=item.ordered_quantity,
                unit_rate=item.unit_rate,
            )
            for item in payload.items
        ]
        created = self.pos.create(po_model)
        return self.pos.get_with_relations(created.id) or created

    def record_grn(
        self,
        project_id: int,
        material_id: int,
        received_quantity: float,
        challan_number: str,
        vehicle_number: str | None,
        purchase_order_id: int | None,
        notes: str | None,
        filename: str,
        content_type: str,
        photo_bytes: bytes,
        user: User,
        storage: StorageService,
    ) -> GoodsReceiptNote:
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        if not self.materials.get(material_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")
        if received_quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Received quantity must be greater than zero.",
            )
        if not challan_number.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Delivery challan / weighbridge slip number is required.",
            )
        if content_type not in ALLOWED_CHALLAN_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mandatory challan photo must be JPEG, PNG, or WebP.",
            )
        if not photo_bytes or len(photo_bytes) > MAX_CHALLAN_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Challan photo size must be between 1 byte and 10 MB.",
            )

        linked_po: PurchaseOrder | None = None
        if purchase_order_id is not None:
            linked_po = (
                self.pos.get_with_relations(purchase_order_id)
                if isinstance(self.db, Session)
                else self.pos.get(purchase_order_id)
            )
            if not linked_po or linked_po.project_id != project_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Linked Purchase Order not found for this project.",
                )
            po_material_ids = {
                mat_id for _, mat_id, *_ in _po_effective_items(linked_po)
            }
            if material_id not in po_material_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="GRN material does not match any line item on linked Purchase Order.",
                )

        storage_key = storage.save_bytes(
            f"grn_challans_p{project_id}", filename or "challan.jpg", photo_bytes
        )
        seq = self.grns.count_for_project(project_id) + 1
        grn_number = f"GRN-{project.code}-{seq:04d}"

        created = self.grns.create(
            GoodsReceiptNote(
                grn_number=grn_number,
                project_id=project_id,
                purchase_order_id=purchase_order_id,
                material_id=material_id,
                received_quantity=received_quantity,
                challan_number=challan_number.strip(),
                vehicle_number=vehicle_number.strip().upper() if vehicle_number else None,
                challan_photo_storage_key=storage_key,
                challan_photo_filename=filename or "challan.jpg",
                challan_photo_content_type=content_type,
                received_by_user_id=user.id,
                received_at=datetime.now(timezone.utc),
                verification_status=GRNVerificationStatus.PENDING_VERIFICATION.value,
                notes=notes.strip() if notes else None,
            )
        )

        if linked_po is not None:
            self._refresh_po_status(linked_po)

        return created

    def _refresh_po_status(self, po: PurchaseOrder) -> None:
        if po.status == POStatus.CANCELLED.value:
            return
        items = _po_effective_items(po)
        if len(items) > 1:
            rec_by_mat = self.grns.sum_by_material_for_po(po.id)
            if not isinstance(rec_by_mat, dict):
                rec_by_mat = {}
            any_received = any(
                rec_by_mat.get(mat_id, 0.0) > 0 for _, mat_id, *_ in items
            )
            all_fulfilled = all(
                rec_by_mat.get(mat_id, 0.0) >= qty
                for _, mat_id, qty, *_ in items
            )
            if not any_received:
                new_status = POStatus.ORDERED
            elif all_fulfilled:
                new_status = POStatus.RECEIVED
            else:
                new_status = POStatus.PARTIALLY_RECEIVED
        else:
            total_received = self.grns.sum_for_po(po.id)
            if total_received <= 0:
                new_status = POStatus.ORDERED
            elif total_received >= po.ordered_quantity:
                new_status = POStatus.RECEIVED
            else:
                new_status = POStatus.PARTIALLY_RECEIVED
        self.pos.update(po, {"status": new_status.value})

    def verify_grn(
        self, grn_id: int, payload: GRNVerifyRequest, user: User
    ) -> GoodsReceiptNote:
        RBACService.require_capability(user, "can_verify_grn")
        grn = self.grns.get(grn_id)
        if not grn:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="GRN not found.")
        ProjectService._ensure_project_access(user, grn.project_id)

        updated = self.grns.update(
            grn,
            {
                "verification_status": payload.verification_status.value,
                "verified_by_user_id": user.id,
                "verified_at": datetime.now(timezone.utc),
                "notes": payload.notes.strip() if payload.notes is not None else grn.notes,
            },
        )
        if updated.purchase_order_id:
            po = (
                self.pos.get_with_relations(updated.purchase_order_id)
                if isinstance(self.db, Session)
                else self.pos.get(updated.purchase_order_id)
            )
            if po:
                self._refresh_po_status(po)
        if (
            payload.verification_status == GRNVerificationStatus.FLAGGED
            and isinstance(self.db, Session)
        ):
            project = self.projects.get(updated.project_id)
            material = self.materials.get(updated.material_id)
            NotificationService(self.db).dispatch_to_rule_targets_non_blocking(
                event_key="grn_flagged",
                project_id=updated.project_id,
                context={
                    "project_name": project.name if project else f"Project #{updated.project_id}",
                    "grn_number": updated.grn_number,
                    "material_name": material.name if material else "Material",
                    "challan_number": updated.challan_number,
                    "notes": updated.notes or "Discrepancy flagged at gate verification",
                },
                reference_type="grn",
                reference_id=updated.id,
                user=user,
            )
        return updated

    def approve_grn_and_raise_bill(
        self,
        grn_id: int,
        payload: GRNApproveAndRaiseBillRequest,
        user: User,
    ) -> GRNApproveAndRaiseBillResponse:
        """Atomically verify a PO-linked GRN and create its 3-way matched Supplier Bill."""
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )

        grn = self.grns.get(grn_id)
        if not grn:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="GRN not found."
            )
        ProjectService._ensure_project_access(user, grn.project_id)
        if grn.verification_status != GRNVerificationStatus.PENDING_VERIFICATION.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"GRN '{grn.grn_number}' is already '{grn.verification_status}'. Only pending GRNs can be approved with a bill.",
            )
        if grn.purchase_order_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PO-linked Gate Entries can raise a Supplier Bill directly. Use normal Approve for non-PO deliveries.",
            )

        project = self.projects.get(grn.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        po = self.pos.get_with_relations(grn.purchase_order_id)
        if not po or po.project_id != grn.project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Linked Purchase Order not found for this project.",
            )
        if po.status == POStatus.CANCELLED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Purchase Order '{po.po_number}' is cancelled.",
            )
        if po.vendor_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Purchase Order must be linked to a registered Material Supplier before billing.",
            )
        vendor = po.vendor or self.vendors.get(po.vendor_id)
        if not vendor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Linked Material Supplier not found.",
            )

        already_billed = self.vendor_bills.sum_billed_qty_for_grn(grn.id)
        remaining_qty = round(grn.received_quantity - already_billed, 4)
        if remaining_qty <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"GRN '{grn.grn_number}' has already been fully billed.",
            )

        net_payable = round(
            payload.base_amount
            + payload.gst_amount
            - payload.tds_deducted
            - payload.debit_note_amount
            - payload.advance_adjusted,
            2,
        )
        if net_payable <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Net payable must be greater than zero after TDS, debit note, and advance adjustments.",
            )

        can_approve_bill = UserRole(user.role) in {
            UserRole.OWNER,
            UserRole.PROJECT_OWNER,
        }
        approve_now = bool(payload.approve_bill_immediately) and can_approve_bill

        now = datetime.now(timezone.utc)
        due_date = payload.due_date or (
            payload.bill_date + timedelta(days=vendor.credit_terms_days)
        )
        seq = self.vendor_bills.count_for_project(grn.project_id) + 1
        bill_number = f"VBILL-{project.code}-{seq:04d}"
        bill_status = (
            VendorBillStatus.APPROVED.value
            if approve_now
            else VendorBillStatus.PENDING_APPROVAL.value
        )

        try:
            # 1. Verify GRN inside the same transaction (no intermediate commit)
            grn.verification_status = GRNVerificationStatus.VERIFIED.value
            grn.verified_by_user_id = user.id
            grn.verified_at = now
            if payload.notes is not None and payload.notes.strip():
                grn.notes = payload.notes.strip()
            self.db.flush()

            # 2. Refresh PO status inside the same transaction
            items = _po_effective_items(po)
            if len(items) > 1:
                rec_by_mat = self.grns.sum_by_material_for_po(po.id)
                if not isinstance(rec_by_mat, dict):
                    rec_by_mat = {}
                any_received = any(
                    rec_by_mat.get(mat_id, 0.0) > 0 for _, mat_id, *_ in items
                )
                all_fulfilled = all(
                    rec_by_mat.get(mat_id, 0.0) >= qty
                    for _, mat_id, qty, *_ in items
                )
                if not any_received:
                    po.status = POStatus.ORDERED.value
                elif all_fulfilled:
                    po.status = POStatus.RECEIVED.value
                else:
                    po.status = POStatus.PARTIALLY_RECEIVED.value
            else:
                total_received = self.grns.sum_for_po(po.id)
                if total_received <= 0:
                    po.status = POStatus.ORDERED.value
                elif total_received >= po.ordered_quantity:
                    po.status = POStatus.RECEIVED.value
                else:
                    po.status = POStatus.PARTIALLY_RECEIVED.value

            # 3. Create 3-way matched Supplier Bill + GRN link inside the same transaction
            bill = VendorBill(
                bill_number=bill_number,
                project_id=grn.project_id,
                vendor_id=vendor.id,
                purchase_order_id=po.id,
                bill_type=VendorBillType.INVOICE.value,
                vendor_invoice_number=payload.vendor_invoice_number,
                bill_date=payload.bill_date,
                due_date=due_date,
                invoiced_quantity=remaining_qty,
                base_amount=payload.base_amount,
                gst_amount=payload.gst_amount,
                tds_deducted=payload.tds_deducted,
                debit_note_amount=payload.debit_note_amount,
                advance_adjusted=payload.advance_adjusted,
                net_payable=net_payable,
                status=bill_status,
                created_by_user_id=user.id,
                approved_by_user_id=user.id if approve_now else None,
                approved_at=now if approve_now else None,
                notes=payload.notes.strip() if payload.notes and payload.notes.strip() else None,
            )
            self.db.add(bill)
            self.db.flush()

            self.db.add(
                VendorBillGrn(
                    vendor_bill_id=bill.id,
                    grn_id=grn.id,
                    billed_quantity=remaining_qty,
                )
            )
            self.db.commit()
            self.db.refresh(grn)
            self.db.refresh(bill)
        except Exception:
            self.db.rollback()
            raise

        return GRNApproveAndRaiseBillResponse(
            grn=to_grn_response(grn),
            bill_id=bill.id,
            bill_number=bill.bill_number,
            bill_status=bill.status,
            net_payable=bill.net_payable,
        )

    def get_grn_photo_bytes(
        self, grn_id: int, user: User, storage: StorageService
    ) -> tuple[GoodsReceiptNote, bytes]:
        grn = self.grns.get(grn_id)
        if not grn:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="GRN not found.")
        ProjectService._ensure_project_access(user, grn.project_id)
        ProjectService._ensure_project_access(user, grn.project_id)
        try:
            content = storage.read_bytes(grn.challan_photo_storage_key)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Challan photo missing from storage.",
            ) from exc
        return grn, content

    def log_consumption(
        self, project_id: int, payload: MaterialConsumptionCreateRequest, user: User
    ) -> MaterialConsumption:
        RBACService.require_capability(user, "can_log_site_progress")
        ProjectService._ensure_project_access(user, project_id)
        if not self.projects.get(project_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        material = self.materials.get(payload.material_id)
        if not material:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")
        if payload.floor_id is not None:
            floor = self.floors.get(payload.floor_id)
            if not floor or floor.project_id != project_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Floor not found for this project.",
                )

        total_grn = self.grns.sum_received_for_material(project_id, payload.material_id)
        total_consumed = self.consumptions.sum_consumed_for_material(
            project_id, payload.material_id
        )
        available = round(total_grn - total_consumed, 4)
        if payload.quantity_consumed > available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Insufficient site stock for {material.name}: "
                    f"available {available:g} {material.unit}, requested {payload.quantity_consumed:g} {material.unit}."
                ),
            )

        created = self.consumptions.create(
            MaterialConsumption(
                project_id=project_id,
                floor_id=payload.floor_id,
                material_id=payload.material_id,
                consumption_date=payload.consumption_date,
                quantity_consumed=payload.quantity_consumed,
                logged_by_user_id=user.id,
                purpose_notes=payload.purpose_notes.strip() if payload.purpose_notes else None,
            )
        )
        if isinstance(self.db, Session):
            project = self.projects.get(project_id)
            boq = self.boqs.get_by_project_and_material(project_id, payload.material_id)
            threshold = (
                boq.low_stock_threshold
                if boq and boq.low_stock_threshold > 0
                else material.default_reorder_level
            )
            new_consumed = round(total_consumed + payload.quantity_consumed, 4)
            new_live = round(total_grn - new_consumed, 4)
            notifier = NotificationService(self.db)
            if threshold > 0 and new_live <= threshold:
                notifier.dispatch_to_rule_targets_non_blocking(
                    event_key="low_stock_alert",
                    project_id=project_id,
                    context={
                        "project_name": project.name if project else f"Project #{project_id}",
                        "material_name": material.name,
                        "live_stock_qty": f"{new_live:g}",
                        "threshold_qty": f"{threshold:g}",
                        "material_unit": material.unit,
                    },
                    reference_type="material",
                    reference_id=material.id,
                    user=user,
                )
            if boq and boq.estimated_quantity > 0 and new_consumed > boq.estimated_quantity:
                notifier.dispatch_to_rule_targets_non_blocking(
                    event_key="boq_overrun_alert",
                    project_id=project_id,
                    context={
                        "project_name": project.name if project else f"Project #{project_id}",
                        "material_name": material.name,
                        "consumed_qty": f"{new_consumed:g}",
                        "estimated_qty": f"{boq.estimated_quantity:g}",
                        "material_unit": material.unit,
                    },
                    reference_type="material",
                    reference_id=material.id,
                    user=user,
                )
        return created

    def get_project_inventory_board(
        self, project_id: int, user: User
    ) -> ProjectInventoryBoardResponse:
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

        materials = self.ensure_default_materials()
        boqs = self.boqs.list_for_project(project_id)
        pos = self.pos.list_for_project(project_id)
        grns = self.grns.list_for_project(project_id)
        consumptions = self.consumptions.list_for_project(project_id, limit=50)

        include_rates = UserRole(user.role) != UserRole.SITE_ENGINEER
        boq_by_mat = {b.material_id: b for b in boqs}

        ordered_by_mat: dict[int, float] = {}
        for po in pos:
            if po.status != POStatus.CANCELLED.value:
                for _, mat_id, qty, *_ in _po_effective_items(po):
                    ordered_by_mat[mat_id] = ordered_by_mat.get(mat_id, 0.0) + qty

        raw_po_rec = self.grns.sum_by_po_and_material(project_id)
        received_by_po_mat = raw_po_rec if isinstance(raw_po_rec, dict) else {}

        grn_by_mat = self.grns.sum_by_material(project_id)
        consumed_by_mat = self.consumptions.sum_by_material(project_id)

        stock_items: list[LiveStockItemResponse] = []
        low_stock_count = 0
        overrun_count = 0

        for mat in materials:
            boq = boq_by_mat.get(mat.id)
            est_qty = boq.estimated_quantity if boq else 0.0
            ordered_qty = ordered_by_mat.get(mat.id, 0.0)
            grn_qty = grn_by_mat.get(mat.id, 0.0)
            consumed_qty = consumed_by_mat.get(mat.id, 0.0)
            live_qty = round(grn_qty - consumed_qty, 3)
            threshold = (
                boq.low_stock_threshold if boq else mat.default_reorder_level
            )

            tracked = boq is not None or ordered_qty > 0 or grn_qty > 0 or consumed_qty > 0
            if not tracked:
                continue

            is_low_stock = live_qty <= threshold
            is_boq_overrun = est_qty > 0 and (
                consumed_qty > est_qty or grn_qty > est_qty
            )
            if is_low_stock:
                low_stock_count += 1
            if is_boq_overrun:
                overrun_count += 1

            est_budget = (
                round(est_qty * boq.estimated_unit_rate, 2)
                if include_rates and boq
                else None
            )

            stock_items.append(
                LiveStockItemResponse(
                    material_id=mat.id,
                    material_code=mat.code,
                    material_name=mat.name,
                    category=mat.category,
                    unit=mat.unit,
                    boq_estimated_qty=est_qty,
                    estimated_budget_amount=est_budget,
                    total_ordered_qty=ordered_qty,
                    total_grn_qty=grn_qty,
                    total_consumed_qty=consumed_qty,
                    live_stock_qty=live_qty,
                    low_stock_threshold=threshold,
                    is_low_stock=is_low_stock,
                    is_boq_overrun=is_boq_overrun,
                    boq_variance_qty=round(est_qty - consumed_qty, 3),
                )
            )

        pending_grns = sum(
            1
            for g in grns
            if g.verification_status == GRNVerificationStatus.PENDING_VERIFICATION.value
        )

        return ProjectInventoryBoardResponse(
            project_id=project.id,
            project_name=project.name,
            project_code=project.code,
            total_materials_tracked=len(stock_items),
            low_stock_alerts_count=low_stock_count,
            boq_overrun_alerts_count=overrun_count,
            pending_grns_count=pending_grns,
            stock_items=stock_items,
            purchase_orders=[
                to_po_response(po, include_rates, received_by_po_mat.get(po.id))
                for po in pos
            ],
            grns=[to_grn_response(grn) for grn in grns],
            recent_consumptions=[to_consumption_response(c) for c in consumptions],
        )

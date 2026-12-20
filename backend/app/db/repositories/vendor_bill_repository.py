from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.goods_receipt_note import GoodsReceiptNote
from app.db.models.purchase_order import PurchaseOrder
from app.db.models.purchase_order_item import PurchaseOrderItem
from app.db.models.vendor_bill import VendorBill, VendorBillStatus
from app.db.models.vendor_bill_grn import VendorBillGrn
from app.db.repositories.base import BaseRepository


class VendorBillRepository(BaseRepository[VendorBill]):
    """Database operations for 3-way matched vendor invoices and PO advances."""

    def __init__(self, db: Session) -> None:
        super().__init__(VendorBill, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(VendorBill.id)).where(
            VendorBill.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def get_with_relations(self, bill_id: int) -> VendorBill | None:
        stmt = (
            select(VendorBill)
            .options(
                selectinload(VendorBill.vendor),
                selectinload(VendorBill.purchase_order)
                .selectinload(PurchaseOrder.items)
                .selectinload(PurchaseOrderItem.material),
                selectinload(VendorBill.purchase_order).selectinload(
                    PurchaseOrder.material
                ),
                selectinload(VendorBill.grn_links)
                .selectinload(VendorBillGrn.grn)
                .selectinload(GoodsReceiptNote.material),
                selectinload(VendorBill.payments),
            )
            .where(VendorBill.id == bill_id)
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[VendorBill]:
        stmt = (
            select(VendorBill)
            .options(
                selectinload(VendorBill.vendor),
                selectinload(VendorBill.purchase_order)
                .selectinload(PurchaseOrder.items)
                .selectinload(PurchaseOrderItem.material),
                selectinload(VendorBill.purchase_order).selectinload(
                    PurchaseOrder.material
                ),
                selectinload(VendorBill.grn_links)
                .selectinload(VendorBillGrn.grn)
                .selectinload(GoodsReceiptNote.material),
                selectinload(VendorBill.payments),
            )
            .where(VendorBill.project_id == project_id)
            .order_by(VendorBill.bill_date.desc(), VendorBill.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def sum_billed_qty_by_grn(self, project_id: int) -> dict[int, float]:
        """Return non-rejected billed quantity grouped by GRN ID for a project."""
        stmt = (
            select(
                VendorBillGrn.grn_id,
                func.coalesce(func.sum(VendorBillGrn.billed_quantity), 0.0),
            )
            .join(VendorBill, VendorBillGrn.vendor_bill_id == VendorBill.id)
            .where(
                VendorBill.project_id == project_id,
                VendorBill.status != VendorBillStatus.REJECTED.value,
            )
            .group_by(VendorBillGrn.grn_id)
        )
        return {int(row[0]): float(row[1]) for row in self.db.execute(stmt).all()}

    def sum_billed_qty_for_grn(self, grn_id: int) -> float:
        """Return total non-rejected quantity already billed against a specific GRN."""
        stmt = (
            select(func.coalesce(func.sum(VendorBillGrn.billed_quantity), 0.0))
            .join(VendorBill, VendorBillGrn.vendor_bill_id == VendorBill.id)
            .where(
                VendorBillGrn.grn_id == grn_id,
                VendorBill.status != VendorBillStatus.REJECTED.value,
            )
        )
        return float(self.db.scalar(stmt) or 0.0)

    def create_grn_links(self, links: list[VendorBillGrn]) -> None:
        if not links:
            return
        self.db.add_all(links)
        self.db.commit()

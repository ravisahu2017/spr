from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.purchase_order import PurchaseOrder
from app.db.models.purchase_order_item import PurchaseOrderItem
from app.db.repositories.base import BaseRepository


class PurchaseOrderRepository(BaseRepository[PurchaseOrder]):
    """Database operations for supplier purchase orders."""

    def __init__(self, db: Session) -> None:
        super().__init__(PurchaseOrder, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(PurchaseOrder.id)).where(
            PurchaseOrder.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def get_with_relations(self, po_id: int) -> PurchaseOrder | None:
        stmt = (
            select(PurchaseOrder)
            .options(
                selectinload(PurchaseOrder.material),
                selectinload(PurchaseOrder.vendor),
                selectinload(PurchaseOrder.created_by),
                selectinload(PurchaseOrder.items).selectinload(
                    PurchaseOrderItem.material
                ),
            )
            .where(PurchaseOrder.id == po_id)
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[PurchaseOrder]:
        stmt = (
            select(PurchaseOrder)
            .options(
                selectinload(PurchaseOrder.material),
                selectinload(PurchaseOrder.vendor),
                selectinload(PurchaseOrder.created_by),
                selectinload(PurchaseOrder.items).selectinload(
                    PurchaseOrderItem.material
                ),
            )
            .where(PurchaseOrder.project_id == project_id)
            .order_by(PurchaseOrder.id.desc())
        )
        return list(self.db.scalars(stmt).all())

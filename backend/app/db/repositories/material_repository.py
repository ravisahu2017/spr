from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.boq_budget import BOQBudget
from app.db.models.goods_receipt_note import GoodsReceiptNote
from app.db.models.material import Material
from app.db.models.material_consumption import MaterialConsumption
from app.db.models.purchase_order import PurchaseOrder
from app.db.models.purchase_order_item import PurchaseOrderItem
from app.db.repositories.base import BaseRepository


class MaterialRepository(BaseRepository[Material]):
    """Database operations for the construction material catalog."""

    def __init__(self, db: Session) -> None:
        super().__init__(Material, db)

    def get_by_code(self, code: str) -> Material | None:
        stmt = select(Material).where(Material.code == code)
        return self.db.scalar(stmt)

    def get_by_name(self, name: str) -> Material | None:
        stmt = select(Material).where(Material.name == name)
        return self.db.scalar(stmt)

    def list_active(self) -> list[Material]:
        stmt = (
            select(Material)
            .where(Material.is_active.is_(True))
            .order_by(Material.category.asc(), Material.name.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_all(self) -> list[Material]:
        stmt = select(Material).order_by(
            Material.is_active.desc(), Material.category.asc(), Material.name.asc()
        )
        return list(self.db.scalars(stmt).all())

    def count_references(self, material_id: int) -> int:
        total = 0
        for model in (
            BOQBudget,
            PurchaseOrder,
            PurchaseOrderItem,
            GoodsReceiptNote,
            MaterialConsumption,
        ):
            total += int(
                self.db.scalar(
                    select(func.count(model.id)).where(model.material_id == material_id)
                )
                or 0
            )
        return total

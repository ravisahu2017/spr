from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.repositories.base import BaseRepository


class GoodsReceiptNoteRepository(BaseRepository[GoodsReceiptNote]):
    """Database operations for gate material receipts (GRNs)."""

    def __init__(self, db: Session) -> None:
        super().__init__(GoodsReceiptNote, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(GoodsReceiptNote.id)).where(
            GoodsReceiptNote.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def list_for_project(self, project_id: int) -> list[GoodsReceiptNote]:
        stmt = (
            select(GoodsReceiptNote)
            .options(
                selectinload(GoodsReceiptNote.material),
                selectinload(GoodsReceiptNote.purchase_order),
                selectinload(GoodsReceiptNote.received_by),
            )
            .where(GoodsReceiptNote.project_id == project_id)
            .order_by(GoodsReceiptNote.received_at.desc(), GoodsReceiptNote.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def sum_for_po(self, po_id: int) -> float:
        stmt = select(func.coalesce(func.sum(GoodsReceiptNote.received_quantity), 0.0)).where(
            GoodsReceiptNote.purchase_order_id == po_id,
            GoodsReceiptNote.verification_status != GRNVerificationStatus.FLAGGED.value,
        )
        return float(self.db.scalar(stmt) or 0.0)

    def sum_by_material_for_po(self, po_id: int) -> dict[int, float]:
        stmt = (
            select(
                GoodsReceiptNote.material_id,
                func.coalesce(func.sum(GoodsReceiptNote.received_quantity), 0.0),
            )
            .where(
                GoodsReceiptNote.purchase_order_id == po_id,
                GoodsReceiptNote.verification_status
                != GRNVerificationStatus.FLAGGED.value,
            )
            .group_by(GoodsReceiptNote.material_id)
        )
        return {int(row[0]): float(row[1]) for row in self.db.execute(stmt).all()}

    def sum_by_po_and_material(self, project_id: int) -> dict[int, dict[int, float]]:
        stmt = (
            select(
                GoodsReceiptNote.purchase_order_id,
                GoodsReceiptNote.material_id,
                func.coalesce(func.sum(GoodsReceiptNote.received_quantity), 0.0),
            )
            .where(
                GoodsReceiptNote.project_id == project_id,
                GoodsReceiptNote.purchase_order_id.is_not(None),
                GoodsReceiptNote.verification_status
                != GRNVerificationStatus.FLAGGED.value,
            )
            .group_by(GoodsReceiptNote.purchase_order_id, GoodsReceiptNote.material_id)
        )
        grouped: dict[int, dict[int, float]] = {}
        for po_id, mat_id, total in self.db.execute(stmt).all():
            if po_id is not None:
                grouped.setdefault(int(po_id), {})[int(mat_id)] = float(total)
        return grouped

    def sum_received_for_material(self, project_id: int, material_id: int) -> float:
        stmt = select(func.coalesce(func.sum(GoodsReceiptNote.received_quantity), 0.0)).where(
            GoodsReceiptNote.project_id == project_id,
            GoodsReceiptNote.material_id == material_id,
            GoodsReceiptNote.verification_status != GRNVerificationStatus.FLAGGED.value,
        )
        return float(self.db.scalar(stmt) or 0.0)

    def sum_by_material(self, project_id: int) -> dict[int, float]:
        stmt = (
            select(
                GoodsReceiptNote.material_id,
                func.coalesce(func.sum(GoodsReceiptNote.received_quantity), 0.0),
            )
            .where(
                GoodsReceiptNote.project_id == project_id,
                GoodsReceiptNote.verification_status
                != GRNVerificationStatus.FLAGGED.value,
            )
            .group_by(GoodsReceiptNote.material_id)
        )
        return {int(row[0]): float(row[1]) for row in self.db.execute(stmt).all()}

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.vendor_payment import VendorPayment
from app.db.repositories.base import BaseRepository


class VendorPaymentRepository(BaseRepository[VendorPayment]):
    """Database operations for vendor invoice disbursements."""

    def __init__(self, db: Session) -> None:
        super().__init__(VendorPayment, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(VendorPayment.id)).where(
            VendorPayment.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def sum_for_bill(self, bill_id: int) -> float:
        stmt = select(func.coalesce(func.sum(VendorPayment.amount_paid), 0.0)).where(
            VendorPayment.bill_id == bill_id
        )
        return float(self.db.scalar(stmt) or 0.0)

    def list_for_project(self, project_id: int) -> list[VendorPayment]:
        stmt = (
            select(VendorPayment)
            .options(
                selectinload(VendorPayment.vendor),
                selectinload(VendorPayment.bill),
                selectinload(VendorPayment.recorded_by),
            )
            .where(VendorPayment.project_id == project_id)
            .order_by(VendorPayment.payment_date.desc(), VendorPayment.id.desc())
        )
        return list(self.db.scalars(stmt).all())

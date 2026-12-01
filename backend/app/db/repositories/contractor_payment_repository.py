from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.contractor_payment import ContractorPayment
from app.db.repositories.base import BaseRepository


class ContractorPaymentRepository(BaseRepository[ContractorPayment]):
    """Database operations for contractor disbursements."""

    def __init__(self, db: Session) -> None:
        super().__init__(ContractorPayment, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(ContractorPayment.id)).where(
            ContractorPayment.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def sum_for_bill(self, bill_id: int) -> float:
        stmt = select(func.coalesce(func.sum(ContractorPayment.amount_paid), 0.0)).where(
            ContractorPayment.bill_id == bill_id
        )
        return float(self.db.scalar(stmt) or 0.0)

    def list_for_project(self, project_id: int) -> list[ContractorPayment]:
        stmt = (
            select(ContractorPayment)
            .options(
                selectinload(ContractorPayment.vendor),
                selectinload(ContractorPayment.bill),
                selectinload(ContractorPayment.recorded_by),
            )
            .where(ContractorPayment.project_id == project_id)
            .order_by(ContractorPayment.payment_date.desc(), ContractorPayment.id.desc())
        )
        return list(self.db.scalars(stmt).all())

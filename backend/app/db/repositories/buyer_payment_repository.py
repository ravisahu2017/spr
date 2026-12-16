from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.buyer_payment import BuyerPayment
from app.db.models.unit import Unit
from app.db.repositories.base import BaseRepository


class BuyerPaymentRepository(BaseRepository[BuyerPayment]):
    """Database operations for buyer collection payments and receipt numbering."""

    def __init__(self, db: Session) -> None:
        super().__init__(BuyerPayment, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(BuyerPayment.id)).where(
            BuyerPayment.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def sum_for_unit(self, unit_id: int) -> float:
        stmt = select(func.coalesce(func.sum(BuyerPayment.amount_received), 0.0)).where(
            BuyerPayment.unit_id == unit_id
        )
        return float(self.db.scalar(stmt) or 0.0)

    def sum_for_demand(self, demand_id: int) -> float:
        stmt = select(func.coalesce(func.sum(BuyerPayment.amount_received), 0.0)).where(
            BuyerPayment.demand_letter_id == demand_id
        )
        return float(self.db.scalar(stmt) or 0.0)

    def get_with_relations(self, payment_id: int) -> BuyerPayment | None:
        stmt = (
            select(BuyerPayment)
            .options(
                selectinload(BuyerPayment.project),
                selectinload(BuyerPayment.unit).selectinload(Unit.floor),
                selectinload(BuyerPayment.buyer),
                selectinload(BuyerPayment.demand_letter),
                selectinload(BuyerPayment.recorded_by),
            )
            .where(BuyerPayment.id == payment_id)
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[BuyerPayment]:
        stmt = (
            select(BuyerPayment)
            .options(
                selectinload(BuyerPayment.unit).selectinload(Unit.floor),
                selectinload(BuyerPayment.buyer),
                selectinload(BuyerPayment.demand_letter),
                selectinload(BuyerPayment.recorded_by),
            )
            .where(BuyerPayment.project_id == project_id)
            .order_by(BuyerPayment.payment_date.desc(), BuyerPayment.id.desc())
        )
        return list(self.db.scalars(stmt).all())

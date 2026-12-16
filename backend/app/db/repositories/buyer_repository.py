from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.buyer import Buyer
from app.db.models.unit import Unit
from app.db.repositories.base import BaseRepository


class BuyerRepository(BaseRepository[Buyer]):
    """Database operations for Buyer and co-applicant KYC records."""

    def __init__(self, db: Session) -> None:
        super().__init__(Buyer, db)

    def get_by_unit_id(self, unit_id: int) -> Buyer | None:
        stmt = (
            select(Buyer)
            .options(selectinload(Buyer.unit).selectinload(Unit.floor))
            .where(Buyer.unit_id == unit_id)
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[Buyer]:
        stmt = (
            select(Buyer)
            .options(selectinload(Buyer.unit).selectinload(Unit.floor))
            .where(Buyer.project_id == project_id)
            .order_by(Buyer.id.desc())
        )
        return list(self.db.scalars(stmt).all())

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.demand_letter import DemandLetter
from app.db.models.unit import Unit
from app.db.repositories.base import BaseRepository


class DemandLetterRepository(BaseRepository[DemandLetter]):
    """Database operations for milestone-triggered payment demand letters."""

    def __init__(self, db: Session) -> None:
        super().__init__(DemandLetter, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(DemandLetter.id)).where(
            DemandLetter.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def get_by_schedule_item_id(self, schedule_item_id: int) -> DemandLetter | None:
        stmt = select(DemandLetter).where(
            DemandLetter.schedule_item_id == schedule_item_id
        )
        return self.db.scalar(stmt)

    def get_with_relations(self, demand_id: int) -> DemandLetter | None:
        stmt = (
            select(DemandLetter)
            .options(
                selectinload(DemandLetter.project),
                selectinload(DemandLetter.unit).selectinload(Unit.floor),
                selectinload(DemandLetter.buyer),
                selectinload(DemandLetter.schedule_item),
                selectinload(DemandLetter.linked_milestone),
                selectinload(DemandLetter.payments),
                selectinload(DemandLetter.issued_by),
            )
            .where(DemandLetter.id == demand_id)
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[DemandLetter]:
        stmt = (
            select(DemandLetter)
            .options(
                selectinload(DemandLetter.project),
                selectinload(DemandLetter.unit).selectinload(Unit.floor),
                selectinload(DemandLetter.buyer),
                selectinload(DemandLetter.schedule_item),
                selectinload(DemandLetter.linked_milestone),
                selectinload(DemandLetter.payments),
            )
            .where(DemandLetter.project_id == project_id)
            .order_by(DemandLetter.demand_date.desc(), DemandLetter.id.desc())
        )
        return list(self.db.scalars(stmt).all())

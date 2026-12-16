from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.unit import Unit
from app.db.models.unit_cost_sheet import UnitCostSheet
from app.db.repositories.base import BaseRepository


class UnitCostSheetRepository(BaseRepository[UnitCostSheet]):
    """Database operations for unit pricing cost sheet quotations."""

    def __init__(self, db: Session) -> None:
        super().__init__(UnitCostSheet, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(UnitCostSheet.id)).where(
            UnitCostSheet.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def get_with_relations(self, cost_sheet_id: int) -> UnitCostSheet | None:
        stmt = (
            select(UnitCostSheet)
            .options(
                selectinload(UnitCostSheet.project),
                selectinload(UnitCostSheet.unit).selectinload(Unit.floor),
                selectinload(UnitCostSheet.created_by),
            )
            .where(UnitCostSheet.id == cost_sheet_id)
        )
        return self.db.scalar(stmt)

    def list_for_unit(self, unit_id: int) -> list[UnitCostSheet]:
        stmt = (
            select(UnitCostSheet)
            .options(
                selectinload(UnitCostSheet.project),
                selectinload(UnitCostSheet.unit).selectinload(Unit.floor),
                selectinload(UnitCostSheet.created_by),
            )
            .where(UnitCostSheet.unit_id == unit_id)
            .order_by(UnitCostSheet.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def list_for_project(self, project_id: int) -> list[UnitCostSheet]:
        stmt = (
            select(UnitCostSheet)
            .options(
                selectinload(UnitCostSheet.project),
                selectinload(UnitCostSheet.unit).selectinload(Unit.floor),
                selectinload(UnitCostSheet.created_by),
            )
            .where(UnitCostSheet.project_id == project_id)
            .order_by(UnitCostSheet.id.desc())
        )
        return list(self.db.scalars(stmt).all())

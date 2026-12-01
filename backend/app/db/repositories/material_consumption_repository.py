from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.material_consumption import MaterialConsumption
from app.db.repositories.base import BaseRepository


class MaterialConsumptionRepository(BaseRepository[MaterialConsumption]):
    """Database operations for daily site material consumptions."""

    def __init__(self, db: Session) -> None:
        super().__init__(MaterialConsumption, db)

    def list_for_project(
        self, project_id: int, limit: int = 100
    ) -> list[MaterialConsumption]:
        stmt = (
            select(MaterialConsumption)
            .options(
                selectinload(MaterialConsumption.material),
                selectinload(MaterialConsumption.floor),
                selectinload(MaterialConsumption.logged_by),
            )
            .where(MaterialConsumption.project_id == project_id)
            .order_by(
                MaterialConsumption.consumption_date.desc(),
                MaterialConsumption.id.desc(),
            )
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def sum_consumed_for_material(self, project_id: int, material_id: int) -> float:
        stmt = select(
            func.coalesce(func.sum(MaterialConsumption.quantity_consumed), 0.0)
        ).where(
            MaterialConsumption.project_id == project_id,
            MaterialConsumption.material_id == material_id,
        )
        return float(self.db.scalar(stmt) or 0.0)

    def sum_by_material(self, project_id: int) -> dict[int, float]:
        stmt = (
            select(
                MaterialConsumption.material_id,
                func.coalesce(func.sum(MaterialConsumption.quantity_consumed), 0.0),
            )
            .where(MaterialConsumption.project_id == project_id)
            .group_by(MaterialConsumption.material_id)
        )
        return {int(row[0]): float(row[1]) for row in self.db.execute(stmt).all()}

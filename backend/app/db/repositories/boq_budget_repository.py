from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.boq_budget import BOQBudget
from app.db.repositories.base import BaseRepository


class BOQBudgetRepository(BaseRepository[BOQBudget]):
    """Database operations for project BOQ budgets."""

    def __init__(self, db: Session) -> None:
        super().__init__(BOQBudget, db)

    def get_by_project_and_material(
        self, project_id: int, material_id: int
    ) -> BOQBudget | None:
        stmt = select(BOQBudget).where(
            BOQBudget.project_id == project_id,
            BOQBudget.material_id == material_id,
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[BOQBudget]:
        stmt = (
            select(BOQBudget)
            .options(selectinload(BOQBudget.material))
            .where(BOQBudget.project_id == project_id)
            .order_by(BOQBudget.id.asc())
        )
        return list(self.db.scalars(stmt).all())

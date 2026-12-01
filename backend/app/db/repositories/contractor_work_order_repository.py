from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.contractor_work_order import ContractorWorkOrder
from app.db.repositories.base import BaseRepository


class ContractorWorkOrderRepository(BaseRepository[ContractorWorkOrder]):
    """Database operations for contractor work orders."""

    def __init__(self, db: Session) -> None:
        super().__init__(ContractorWorkOrder, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(ContractorWorkOrder.id)).where(
            ContractorWorkOrder.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def list_for_project(self, project_id: int) -> list[ContractorWorkOrder]:
        stmt = (
            select(ContractorWorkOrder)
            .options(selectinload(ContractorWorkOrder.vendor))
            .where(ContractorWorkOrder.project_id == project_id)
            .order_by(ContractorWorkOrder.id.desc())
        )
        return list(self.db.scalars(stmt).all())

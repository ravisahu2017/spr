from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.contractor_bill import ContractorBill
from app.db.models.project_milestone import ProjectMilestone
from app.db.repositories.base import BaseRepository


class ContractorBillRepository(BaseRepository[ContractorBill]):
    """Database operations for milestone-linked contractor bills."""

    def __init__(self, db: Session) -> None:
        super().__init__(ContractorBill, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(ContractorBill.id)).where(
            ContractorBill.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def get_with_relations(self, bill_id: int) -> ContractorBill | None:
        stmt = (
            select(ContractorBill)
            .options(
                selectinload(ContractorBill.vendor),
                selectinload(ContractorBill.work_order),
                selectinload(ContractorBill.linked_milestone).selectinload(
                    ProjectMilestone.floor
                ),
                selectinload(ContractorBill.payments),
            )
            .where(ContractorBill.id == bill_id)
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[ContractorBill]:
        stmt = (
            select(ContractorBill)
            .options(
                selectinload(ContractorBill.vendor),
                selectinload(ContractorBill.work_order),
                selectinload(ContractorBill.linked_milestone).selectinload(
                    ProjectMilestone.floor
                ),
                selectinload(ContractorBill.payments),
            )
            .where(ContractorBill.project_id == project_id)
            .order_by(ContractorBill.bill_date.desc(), ContractorBill.id.desc())
        )
        return list(self.db.scalars(stmt).all())

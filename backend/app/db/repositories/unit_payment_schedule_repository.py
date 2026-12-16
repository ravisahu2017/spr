from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.project_milestone import ProjectMilestone
from app.db.models.unit_payment_schedule import UnitPaymentSchedule
from app.db.repositories.base import BaseRepository


class UnitPaymentScheduleRepository(BaseRepository[UnitPaymentSchedule]):
    """Database operations for unit-specific installment schedules."""

    def __init__(self, db: Session) -> None:
        super().__init__(UnitPaymentSchedule, db)

    def list_for_unit(self, unit_id: int) -> list[UnitPaymentSchedule]:
        stmt = (
            select(UnitPaymentSchedule)
            .options(
                selectinload(UnitPaymentSchedule.cost_sheet),
                selectinload(UnitPaymentSchedule.template),
                selectinload(UnitPaymentSchedule.linked_milestone).selectinload(
                    ProjectMilestone.floor
                ),
            )
            .where(UnitPaymentSchedule.unit_id == unit_id)
            .order_by(UnitPaymentSchedule.sequence_order.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_for_cost_sheet(self, cost_sheet_id: int) -> list[UnitPaymentSchedule]:
        stmt = (
            select(UnitPaymentSchedule)
            .options(
                selectinload(UnitPaymentSchedule.linked_milestone).selectinload(
                    ProjectMilestone.floor
                ),
            )
            .where(UnitPaymentSchedule.cost_sheet_id == cost_sheet_id)
            .order_by(UnitPaymentSchedule.sequence_order.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_for_project(self, project_id: int) -> list[UnitPaymentSchedule]:
        stmt = (
            select(UnitPaymentSchedule)
            .options(
                selectinload(UnitPaymentSchedule.cost_sheet),
                selectinload(UnitPaymentSchedule.template),
                selectinload(UnitPaymentSchedule.linked_milestone).selectinload(
                    ProjectMilestone.floor
                ),
            )
            .where(UnitPaymentSchedule.project_id == project_id)
            .order_by(
                UnitPaymentSchedule.unit_id.asc(),
                UnitPaymentSchedule.sequence_order.asc(),
            )
        )
        return list(self.db.scalars(stmt).all())

    def list_by_milestone(self, milestone_id: int) -> list[UnitPaymentSchedule]:
        stmt = (
            select(UnitPaymentSchedule)
            .options(
                selectinload(UnitPaymentSchedule.linked_milestone).selectinload(
                    ProjectMilestone.floor
                ),
            )
            .where(UnitPaymentSchedule.linked_milestone_id == milestone_id)
            .order_by(UnitPaymentSchedule.unit_id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def count_for_template(self, template_id: int) -> int:
        stmt = select(func.count(UnitPaymentSchedule.id)).where(
            UnitPaymentSchedule.template_id == template_id
        )
        return int(self.db.scalar(stmt) or 0)

    def replace_unit_schedule(
        self, unit_id: int, items: list[UnitPaymentSchedule]
    ) -> list[UnitPaymentSchedule]:
        self.db.execute(
            delete(UnitPaymentSchedule).where(UnitPaymentSchedule.unit_id == unit_id)
        )
        self.db.add_all(items)
        self.db.commit()
        return self.list_for_unit(unit_id)

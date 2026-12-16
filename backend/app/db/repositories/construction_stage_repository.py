from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.construction_stage import ConstructionStage
from app.db.models.payment_plan_milestone import PaymentPlanMilestone
from app.db.models.project_milestone import ProjectMilestone
from app.db.repositories.base import BaseRepository


class ConstructionStageRepository(BaseRepository[ConstructionStage]):
    """Database operations for standardized construction stages."""

    def __init__(self, db: Session) -> None:
        super().__init__(ConstructionStage, db)

    def get_by_name(self, name: str) -> ConstructionStage | None:
        stmt = select(ConstructionStage).where(ConstructionStage.name == name)
        return self.db.scalar(stmt)

    def list_ordered(self, active_only: bool = True) -> list[ConstructionStage]:
        stmt = select(ConstructionStage)
        if active_only:
            stmt = stmt.where(ConstructionStage.is_active.is_(True))
        stmt = stmt.order_by(
            ConstructionStage.sequence_order.asc(), ConstructionStage.id.asc()
        )
        return list(self.db.scalars(stmt).all())

    def count_references(self, stage: ConstructionStage) -> int:
        milestone_refs = int(
            self.db.scalar(
                select(func.count(ProjectMilestone.id)).where(
                    ProjectMilestone.stage_id == stage.id
                )
            )
            or 0
        )
        plan_refs = int(
            self.db.scalar(
                select(func.count(PaymentPlanMilestone.id)).where(
                    PaymentPlanMilestone.construction_stage_name == stage.name
                )
            )
            or 0
        )
        return milestone_refs + plan_refs

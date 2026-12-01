from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.project_milestone import ProjectMilestone
from app.db.repositories.base import BaseRepository


class ProjectMilestoneRepository(BaseRepository[ProjectMilestone]):
    """Database operations for project and floor-wise milestones."""

    def __init__(self, db: Session) -> None:
        super().__init__(ProjectMilestone, db)

    def list_for_project(self, project_id: int) -> list[ProjectMilestone]:
        stmt = (
            select(ProjectMilestone)
            .options(selectinload(ProjectMilestone.floor))
            .where(ProjectMilestone.project_id == project_id)
            .order_by(ProjectMilestone.sequence_order.asc(), ProjectMilestone.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_with_floor(self, milestone_id: int) -> ProjectMilestone | None:
        stmt = (
            select(ProjectMilestone)
            .options(selectinload(ProjectMilestone.floor))
            .where(ProjectMilestone.id == milestone_id)
        )
        return self.db.scalar(stmt)

    def find_existing(
        self, project_id: int, floor_id: int | None, stage_id: int
    ) -> ProjectMilestone | None:
        floor_filter = (
            ProjectMilestone.floor_id.is_(None)
            if floor_id is None
            else ProjectMilestone.floor_id == floor_id
        )
        stmt = select(ProjectMilestone).where(
            ProjectMilestone.project_id == project_id,
            floor_filter,
            ProjectMilestone.stage_id == stage_id,
        )
        return self.db.scalar(stmt)

    def create_many(self, milestones: list[ProjectMilestone]) -> list[ProjectMilestone]:
        self.db.add_all(milestones)
        self.db.commit()
        for m in milestones:
            self.db.refresh(m)
        return milestones

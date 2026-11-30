from collections.abc import Sequence
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.project import Project
from app.db.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    """Database operations for development projects."""

    def __init__(self, db: Session) -> None:
        super().__init__(Project, db)

    def get_by_code(self, code: str) -> Project | None:
        stmt = select(Project).where(Project.code == code)
        return self.db.scalar(stmt)

    def get_by_name(self, name: str) -> Project | None:
        stmt = select(Project).where(Project.name == name)
        return self.db.scalar(stmt)

    def get_with_floors(self, project_id: int) -> Project | None:
        stmt = (
            select(Project)
            .options(selectinload(Project.floors))
            .where(Project.id == project_id)
        )
        return self.db.scalar(stmt)

    def list_projects(
        self,
        project_ids: Sequence[int] | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Project]:
        stmt = (
            select(Project)
            .options(selectinload(Project.floors))
            .order_by(Project.id.asc())
            .offset(skip)
            .limit(limit)
        )
        if project_ids is not None:
            stmt = stmt.where(Project.id.in_(list(project_ids)))
        return list(self.db.scalars(stmt).all())

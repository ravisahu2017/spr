from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.site_progress_log import SiteProgressLog
from app.db.repositories.base import BaseRepository


class SiteProgressLogRepository(BaseRepository[SiteProgressLog]):
    """Database operations for immutable site engineer progress logs."""

    def __init__(self, db: Session) -> None:
        super().__init__(SiteProgressLog, db)

    def list_for_project(
        self, project_id: int, limit: int = 50
    ) -> list[SiteProgressLog]:
        stmt = (
            select(SiteProgressLog)
            .options(
                selectinload(SiteProgressLog.photos),
                selectinload(SiteProgressLog.logged_by),
                selectinload(SiteProgressLog.milestone),
            )
            .where(SiteProgressLog.project_id == project_id)
            .order_by(SiteProgressLog.log_date.desc(), SiteProgressLog.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def get_with_relations(self, log_id: int) -> SiteProgressLog | None:
        stmt = (
            select(SiteProgressLog)
            .options(
                selectinload(SiteProgressLog.photos),
                selectinload(SiteProgressLog.logged_by),
                selectinload(SiteProgressLog.milestone),
            )
            .where(SiteProgressLog.id == log_id)
        )
        return self.db.scalar(stmt)

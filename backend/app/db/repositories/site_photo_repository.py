from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.project_milestone import ProjectMilestone
from app.db.models.site_photo import SitePhoto
from app.db.models.site_progress_log import SiteProgressLog
from app.db.repositories.base import BaseRepository


class SitePhotoRepository(BaseRepository[SitePhoto]):
    """Database operations for timestamped site progress photos."""

    def __init__(self, db: Session) -> None:
        super().__init__(SitePhoto, db)

    def list_recent_for_project(
        self, project_id: int, limit: int = 24
    ) -> list[SitePhoto]:
        stmt = (
            select(SitePhoto)
            .where(SitePhoto.project_id == project_id)
            .order_by(SitePhoto.captured_at.desc(), SitePhoto.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_recent_all(self, limit: int = 12) -> list[SitePhoto]:
        stmt = (
            select(SitePhoto)
            .options(
                selectinload(SitePhoto.progress_log)
                .selectinload(SiteProgressLog.milestone)
                .selectinload(ProjectMilestone.floor),
                selectinload(SitePhoto.progress_log).selectinload(
                    SiteProgressLog.logged_by
                ),
            )
            .order_by(SitePhoto.captured_at.desc(), SitePhoto.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

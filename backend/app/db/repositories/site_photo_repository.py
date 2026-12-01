from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.site_photo import SitePhoto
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

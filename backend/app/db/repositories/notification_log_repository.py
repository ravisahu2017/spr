from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models.notification_log import NotificationLog
from app.db.repositories.base import BaseRepository


class NotificationLogRepository(BaseRepository[NotificationLog]):
    """Database operations for the central notification delivery audit log."""

    def __init__(self, db: Session) -> None:
        super().__init__(NotificationLog, db)

    def list_filtered(
        self,
        *,
        project_id: int | None = None,
        project_ids: list[int] | None = None,
        category: str | None = None,
        channel_mode: str | None = None,
        status: str | None = None,
        event_key: str | None = None,
        search: str | None = None,
        exclude_financial: bool = False,
        limit: int = 100,
    ) -> list[NotificationLog]:
        stmt = select(NotificationLog)
        if project_id is not None:
            stmt = stmt.where(NotificationLog.project_id == project_id)
        elif project_ids is not None:
            stmt = stmt.where(NotificationLog.project_id.in_(project_ids))
        if category is not None:
            stmt = stmt.where(NotificationLog.category == category)
        if channel_mode is not None:
            stmt = stmt.where(NotificationLog.channel_mode == channel_mode)
        if status is not None:
            stmt = stmt.where(NotificationLog.status == status)
        if event_key is not None:
            stmt = stmt.where(NotificationLog.event_key == event_key)
        if exclude_financial:
            stmt = stmt.where(NotificationLog.is_financial.is_(False))
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    NotificationLog.recipient_name.ilike(pattern),
                    NotificationLog.recipient_phone.ilike(pattern),
                    NotificationLog.event_key.ilike(pattern),
                    NotificationLog.message_text.ilike(pattern),
                )
            )
        stmt = stmt.order_by(
            NotificationLog.created_at.desc(), NotificationLog.id.desc()
        ).limit(limit)
        return list(self.db.scalars(stmt).all())

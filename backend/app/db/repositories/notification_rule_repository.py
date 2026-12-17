from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.notification_rule import NotificationRule
from app.db.repositories.base import BaseRepository


class NotificationRuleRepository(BaseRepository[NotificationRule]):
    """Database operations for Owner-managed notification event rules."""

    def __init__(self, db: Session) -> None:
        super().__init__(NotificationRule, db)

    def count_all(self) -> int:
        return int(self.db.scalar(select(func.count(NotificationRule.id))) or 0)

    def get_by_event_key(self, event_key: str) -> NotificationRule | None:
        stmt = select(NotificationRule).where(NotificationRule.event_key == event_key)
        return self.db.scalar(stmt)

    def list_ordered(self, category: str | None = None) -> list[NotificationRule]:
        stmt = select(NotificationRule)
        if category is not None:
            stmt = stmt.where(NotificationRule.category == category)
        stmt = stmt.order_by(
            NotificationRule.sort_order.asc(), NotificationRule.id.asc()
        )
        return list(self.db.scalars(stmt).all())

    def create_many(self, items: list[NotificationRule]) -> list[NotificationRule]:
        if not items:
            return []
        self.db.add_all(items)
        self.db.commit()
        return items

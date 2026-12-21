from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models.faq_item import FaqItem
from app.db.repositories.base import BaseRepository


class FaqItemRepository(BaseRepository[FaqItem]):
    """Database operations for Help & FAQ action guides."""

    def __init__(self, db: Session) -> None:
        super().__init__(FaqItem, db)

    def count_all(self) -> int:
        return int(self.db.scalar(select(func.count(FaqItem.id))) or 0)

    def get_by_question(self, question: str) -> FaqItem | None:
        return self.db.scalar(select(FaqItem).where(FaqItem.question == question))

    def list_all(self, active_only: bool = True) -> list[FaqItem]:
        stmt = select(FaqItem)
        if active_only:
            stmt = stmt.where(FaqItem.is_active.is_(True))
        stmt = stmt.order_by(FaqItem.module.asc(), FaqItem.sort_order.asc(), FaqItem.id.asc())
        return list(self.db.scalars(stmt).all())

    def create_many(self, items: list[FaqItem]) -> list[FaqItem]:
        if not items:
            return []
        self.db.add_all(items)
        self.db.commit()
        return items

    def delete_obsolete_system_rows(self, active_questions: set[str]) -> int:
        """Remove system-seeded rows no longer in DEFAULT_FAQ_ITEMS while keeping custom SOPs."""
        if not active_questions:
            return 0
        stmt = delete(FaqItem).where(
            FaqItem.created_by_user_id.is_(None),
            ~FaqItem.question.in_(active_questions),
        )
        res = self.db.execute(stmt)
        self.db.commit()
        return res.rowcount if isinstance(res.rowcount, int) else 0

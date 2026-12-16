from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.master_option import MasterOption
from app.db.repositories.base import BaseRepository


class MasterOptionRepository(BaseRepository[MasterOption]):
    """Database operations for dynamic dropdown MasterOption entries."""

    def __init__(self, db: Session) -> None:
        super().__init__(MasterOption, db)

    def count_all(self) -> int:
        return int(self.db.scalar(select(func.count(MasterOption.id))) or 0)

    def get_by_category_and_code(
        self, category: str, code: str
    ) -> MasterOption | None:
        stmt = select(MasterOption).where(
            MasterOption.category == category,
            MasterOption.code == code,
        )
        return self.db.scalar(stmt)

    def list_options(
        self,
        category: str | None = None,
        active_only: bool = True,
    ) -> list[MasterOption]:
        stmt = select(MasterOption)
        if category is not None:
            stmt = stmt.where(MasterOption.category == category)
        if active_only:
            stmt = stmt.where(MasterOption.is_active.is_(True))
        stmt = stmt.order_by(
            MasterOption.category.asc(),
            MasterOption.sort_order.asc(),
            MasterOption.id.asc(),
        )
        return list(self.db.scalars(stmt).all())

    def create_many(self, items: list[MasterOption]) -> list[MasterOption]:
        if not items:
            return []
        self.db.add_all(items)
        self.db.commit()
        return items

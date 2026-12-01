from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.material import Material
from app.db.repositories.base import BaseRepository


class MaterialRepository(BaseRepository[Material]):
    """Database operations for the construction material catalog."""

    def __init__(self, db: Session) -> None:
        super().__init__(Material, db)

    def get_by_code(self, code: str) -> Material | None:
        stmt = select(Material).where(Material.code == code)
        return self.db.scalar(stmt)

    def list_active(self) -> list[Material]:
        stmt = (
            select(Material)
            .where(Material.is_active.is_(True))
            .order_by(Material.category.asc(), Material.name.asc())
        )
        return list(self.db.scalars(stmt).all())

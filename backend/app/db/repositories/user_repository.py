from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.user import User, UserRole
from app.db.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Database operations for staff user accounts."""

    def __init__(self, db: Session) -> None:
        super().__init__(User, db)

    def get_by_phone(self, phone: str) -> User | None:
        stmt = select(User).where(User.phone == phone)
        return self.db.scalar(stmt)

    def list_users(self, skip: int = 0, limit: int = 100) -> list[User]:
        stmt = select(User).order_by(User.id.asc()).offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def count_users(self) -> int:
        stmt = select(func.count(User.id))
        return int(self.db.scalar(stmt) or 0)

    def count_active_owners(self) -> int:
        stmt = select(func.count(User.id)).where(
            User.role == UserRole.OWNER.value,
            User.is_active.is_(True),
        )
        return int(self.db.scalar(stmt) or 0)

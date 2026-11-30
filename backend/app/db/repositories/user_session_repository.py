from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.user_session import UserSession
from app.db.repositories.base import BaseRepository


class UserSessionRepository(BaseRepository[UserSession]):
    """Database operations for user authentication sessions."""

    def __init__(self, db: Session) -> None:
        super().__init__(UserSession, db)

    def get_active_by_token_hash(self, token_hash: str) -> UserSession | None:
        now = datetime.now(timezone.utc)
        stmt = select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked.is_(False),
            UserSession.expires_at > now,
        )
        return self.db.scalar(stmt)

    def revoke_by_token_hash(self, token_hash: str) -> bool:
        stmt = select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked.is_(False),
        )
        session = self.db.scalar(stmt)
        if not session:
            return False
        session.revoked = True
        self.db.add(session)
        self.db.commit()
        return True

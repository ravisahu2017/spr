from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from app.db.models.user import User, UserRole
from app.db.models.user_session import UserSession
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.user_session_repository import UserSessionRepository


def test_user_repository_queries() -> None:
    mock_db = MagicMock()
    expected_user = User(
        id=1,
        full_name="Rajesh Sharma",
        phone="9999000001",
        role=UserRole.OWNER.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
    )
    mock_db.scalar.return_value = expected_user
    repo = UserRepository(mock_db)

    found = repo.get_by_phone("9999000001")
    assert found is expected_user
    mock_db.scalar.assert_called_once()

    mock_db.scalar.return_value = 3
    assert repo.count_users() == 3

    mock_db.scalars.return_value.all.return_value = [expected_user]
    assert repo.list_users() == [expected_user]


def test_user_session_repository_active_and_revoke() -> None:
    mock_db = MagicMock()
    session = UserSession(
        id=10,
        user_id=1,
        token_hash="abc",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        revoked=False,
    )
    mock_db.scalar.return_value = session
    repo = UserSessionRepository(mock_db)

    assert repo.get_active_by_token_hash("abc") is session
    assert repo.revoke_by_token_hash("abc") is True
    assert session.revoked is True
    mock_db.commit.assert_called_once()

    mock_db.scalar.return_value = None
    assert repo.revoke_by_token_hash("missing") is False

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.user import User, UserRole
from app.db.models.user_session import UserSession
from app.db.session import get_db
from app.main import app
from app.services.auth_service import AuthService, hash_password, verify_password


def _make_user(role: UserRole = UserRole.OWNER, is_active: bool = True) -> User:
    return User(
        id=1,
        full_name="Rajesh Sharma",
        phone="9999000001",
        email="owner@sprhomes.in",
        role=role.value,
        password_hash=hash_password("owner123"),
        assigned_project_ids=[],
        is_active=is_active,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("secret-123")
    assert hashed.startswith("scrypt$")
    assert verify_password("secret-123", hashed) is True
    assert verify_password("wrong", hashed) is False
    assert verify_password("secret-123", "invalid-format") is False


def test_auth_service_login_success_and_failures() -> None:
    mock_db = MagicMock()
    service = AuthService(mock_db)
    user = _make_user()

    service.users = MagicMock()
    service.sessions = MagicMock()
    service.users.get_by_phone.return_value = user
    service.sessions.create.side_effect = lambda s: s

    token, session, authed = service.login("99990 00001", "owner123")
    assert len(token) > 20
    assert session.user_id == user.id
    assert authed is user

    with pytest.raises(HTTPException) as exc:
        service.login("9999000001", "bad-password")
    assert exc.value.status_code == 401

    inactive = _make_user(is_active=False)
    service.users.get_by_phone.return_value = inactive
    with pytest.raises(HTTPException) as exc_inactive:
        service.login("9999000001", "owner123")
    assert exc_inactive.value.status_code == 403


def test_auth_service_authenticate_token_and_logout() -> None:
    mock_db = MagicMock()
    service = AuthService(mock_db)
    user = _make_user()
    active_session = UserSession(
        id=1,
        user_id=user.id,
        token_hash="hash",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        revoked=False,
    )

    service.sessions = MagicMock()
    service.users = MagicMock()
    service.sessions.get_active_by_token_hash.return_value = active_session
    service.users.get.return_value = user

    assert service.authenticate_token("raw-token") is user

    service.sessions.get_active_by_token_hash.return_value = None
    with pytest.raises(HTTPException) as exc:
        service.authenticate_token("expired")
    assert exc.value.status_code == 401

    service.sessions.revoke_by_token_hash.return_value = True
    assert service.logout("raw-token") is True


def test_auth_me_endpoint_requires_auth_and_returns_capabilities() -> None:
    mock_db = MagicMock()
    user = _make_user(role=UserRole.SITE_ENGINEER)

    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        unauth = client.get("/api/v1/auth/me")
        assert unauth.status_code == 401

        app.dependency_overrides[get_current_user] = lambda: user
        res = client.get("/api/v1/auth/me")
        assert res.status_code == 200
        body = res.json()
        assert body["role"] == "site_engineer"
        assert body["capabilities"]["can_log_site_progress"] is True
        assert body["capabilities"]["can_view_sales_pricing"] is False
        assert body["capabilities"]["can_view_profit_margins"] is False
    finally:
        app.dependency_overrides.clear()

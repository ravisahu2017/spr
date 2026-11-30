from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.db.models.user import User, UserRole
from app.models.user import UserCreateRequest, UserUpdateRequest
from app.services.user_service import UserService


def _owner() -> User:
    return User(
        id=1,
        full_name="Rajesh Sharma",
        phone="9999000001",
        role=UserRole.OWNER.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def test_create_user_and_duplicate_phone_conflict() -> None:
    mock_db = MagicMock()
    service = UserService(mock_db)
    service.users = MagicMock()
    service.users.get_by_phone.return_value = None
    service.users.create.side_effect = lambda u: u

    created = service.create_user(
        UserCreateRequest(
            full_name="Site Engineer One",
            phone="99990 00010",
            role=UserRole.SITE_ENGINEER,
            password="password123",
            assigned_project_ids=[1, 2],
        )
    )
    assert created.phone == "9999000010"
    assert created.role == UserRole.SITE_ENGINEER.value
    assert created.assigned_project_ids == [1, 2]

    service.users.get_by_phone.return_value = created
    with pytest.raises(HTTPException) as exc:
        service.create_user(
            UserCreateRequest(
                full_name="Duplicate",
                phone="9999000010",
                role=UserRole.SITE_ENGINEER,
                password="password123",
            )
        )
    assert exc.value.status_code == 409


def test_update_user_prevents_owner_self_lockout() -> None:
    mock_db = MagicMock()
    service = UserService(mock_db)
    owner = _owner()
    service.users = MagicMock()
    service.users.get.return_value = owner

    with pytest.raises(HTTPException) as exc_deactivate:
        service.update_user(
            owner.id, UserUpdateRequest(is_active=False), acting_user=owner
        )
    assert exc_deactivate.value.status_code == 400

    with pytest.raises(HTTPException) as exc_demote:
        service.update_user(
            owner.id, UserUpdateRequest(role=UserRole.SITE_ENGINEER), acting_user=owner
        )
    assert exc_demote.value.status_code == 400

    service.users.get.return_value = None
    with pytest.raises(HTTPException) as exc_missing:
        service.update_user(
            999, UserUpdateRequest(full_name="Updated Name"), acting_user=owner
        )
    assert exc_missing.value.status_code == 404

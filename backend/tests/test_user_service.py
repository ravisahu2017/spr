from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.db.base import Base
from app.db.models.user import User, UserRole
from app.db.models.user_session import UserSession
from app.db.session import get_db
from app.main import app
from app.models.user import UserCreateRequest, UserUpdateRequest
from app.services.auth_service import hash_password
from app.services.user_service import UserService


def _sqlite_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SessionLocal()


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


def test_edit_existing_user_access_validation_and_session_revocation() -> None:
    db = _sqlite_session()
    try:
        owner = User(
            full_name="Primary Owner",
            phone="9999000001",
            role=UserRole.OWNER.value,
            password_hash=hash_password("ownerpass"),
            assigned_project_ids=[],
            is_active=True,
        )
        other_owner = User(
            full_name="Second Owner",
            phone="9999000002",
            role=UserRole.OWNER.value,
            password_hash=hash_password("ownerpass2"),
            assigned_project_ids=[],
            is_active=True,
        )
        staff = User(
            full_name="Suresh Site",
            phone="9999000003",
            role=UserRole.SITE_ENGINEER.value,
            password_hash=hash_password("sitepass"),
            assigned_project_ids=[1],
            is_active=True,
        )
        db.add_all([owner, other_owner, staff])
        db.commit()
        db.refresh(owner)
        db.refresh(other_owner)
        db.refresh(staff)

        def _add_session(user_id: int, token_hash: str) -> UserSession:
            sess = UserSession(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=datetime.now(timezone.utc) + timedelta(days=1),
                revoked=False,
            )
            db.add(sess)
            db.commit()
            db.refresh(sess)
            return sess

        service = UserService(db)

        # Profile-only update keeps active session intact
        sess1 = _add_session(staff.id, "hash-profile")
        updated_profile = service.update_user(
            staff.id,
            UserUpdateRequest(full_name="Suresh Kumar", email="suresh@spr.local"),
            acting_user=owner,
        )
        assert updated_profile.full_name == "Suresh Kumar"
        db.refresh(sess1)
        assert sess1.revoked is False

        # Promoting to Project Owner without assigned projects returns 400
        with pytest.raises(HTTPException) as po_exc:
            service.update_user(
                staff.id,
                UserUpdateRequest(role=UserRole.PROJECT_OWNER, assigned_project_ids=[]),
                acting_user=owner,
            )
        assert po_exc.value.status_code == 400

        # Promoting to Project Owner with projects updates scope and revokes active sessions
        promoted = service.update_user(
            staff.id,
            UserUpdateRequest(role=UserRole.PROJECT_OWNER, assigned_project_ids=[1, 2]),
            acting_user=owner,
        )
        assert promoted.role == UserRole.PROJECT_OWNER.value
        assert promoted.assigned_project_ids == [1, 2]
        db.refresh(sess1)
        assert sess1.revoked is True

        # Changing to Accounts & Sales clears assigned_project_ids and revokes sessions
        sess2 = _add_session(staff.id, "hash-role-change")
        moved_sales = service.update_user(
            staff.id,
            UserUpdateRequest(role=UserRole.ACCOUNTS_SALES, assigned_project_ids=[1]),
            acting_user=owner,
        )
        assert moved_sales.role == UserRole.ACCOUNTS_SALES.value
        assert moved_sales.assigned_project_ids == []
        db.refresh(sess2)
        assert sess2.revoked is True

        # Deactivating second owner is allowed, then last active owner cannot be deactivated/demoted
        service.update_user(
            other_owner.id, UserUpdateRequest(is_active=False), acting_user=owner
        )
        with pytest.raises(HTTPException) as last_exc:
            service.update_user(
                owner.id,
                UserUpdateRequest(role=UserRole.SITE_ENGINEER),
                acting_user=other_owner,
            )
        assert last_exc.value.status_code == 400

        # HTTP PATCH endpoint RBAC check (Accounts/Sales 403, Owner 200)
        active = {"user": moved_sales}

        def override_db():
            yield db

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user] = lambda: active["user"]
        try:
            client = TestClient(app)
            assert (
                client.patch(
                    f"/api/v1/users/{staff.id}",
                    json={"role": "site_engineer", "assigned_project_ids": [1]},
                ).status_code
                == 403
            )
            active["user"] = owner
            res = client.patch(
                f"/api/v1/users/{staff.id}",
                json={
                    "role": "site_engineer",
                    "assigned_project_ids": [2],
                    "is_active": True,
                },
            )
            assert res.status_code == 200
            assert res.json()["role"] == "site_engineer"
            assert res.json()["assigned_project_ids"] == [2]
        finally:
            app.dependency_overrides.clear()
    finally:
        db.close()

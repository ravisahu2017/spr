from fastapi import HTTPException
import pytest
from sqlalchemy.orm import Session

from app.db.create_owner import create_owner_account
from app.db.models.user import UserRole
from app.services.auth_service import verify_password


def test_create_owner_account_creates_active_owner_with_hashed_password(
    db_session: Session,
) -> None:
    user = create_owner_account(
        db_session,
        full_name="Suresh Agarwal",
        phone="98110 12345",
        password="StrongPassword!1",
        email="owner@sprinfrahomes.com",
    )

    assert user.id is not None
    assert user.full_name == "Suresh Agarwal"
    assert user.phone == "9811012345"
    assert user.email == "owner@sprinfrahomes.com"
    assert user.role == UserRole.OWNER.value
    assert user.is_active is True
    assert verify_password("StrongPassword!1", user.password_hash)


def test_create_owner_account_rejects_duplicate_phone(db_session: Session) -> None:
    create_owner_account(
        db_session,
        full_name="Owner One",
        phone="9811000001",
        password="StrongPassword!1",
    )

    with pytest.raises(HTTPException) as exc_info:
        create_owner_account(
            db_session,
            full_name="Owner Two",
            phone="9811000001",
            password="StrongPassword!2",
        )

    assert exc_info.value.status_code == 409

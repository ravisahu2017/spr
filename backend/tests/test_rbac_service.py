from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.main import app
from app.services.rbac_service import RBACService


def _user(role: UserRole) -> User:
    return User(
        id=1,
        full_name="Test User",
        phone="9999000099",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def test_role_capabilities_matrix() -> None:
    owner_caps = RBACService.get_capabilities(UserRole.OWNER)
    project_owner_caps = RBACService.get_capabilities(UserRole.PROJECT_OWNER)
    eng_caps = RBACService.get_capabilities(UserRole.SITE_ENGINEER)
    sales_caps = RBACService.get_capabilities(UserRole.ACCOUNTS_SALES)

    assert owner_caps.can_manage_users is True
    assert owner_caps.can_view_profit_margins is True

    assert project_owner_caps.can_log_site_progress is True
    assert project_owner_caps.can_modify_verified_site_logs is True
    assert project_owner_caps.can_verify_grn is True
    assert project_owner_caps.can_view_profit_margins is True
    assert project_owner_caps.can_manage_users is False
    assert project_owner_caps.can_delete_audit_trails is False

    assert eng_caps.can_log_site_progress is True
    assert eng_caps.can_view_sales_pricing is False
    assert eng_caps.can_manage_collections is False
    assert eng_caps.can_view_profit_margins is False

    assert sales_caps.can_view_sales_pricing is True
    assert sales_caps.can_manage_collections is True
    assert sales_caps.can_modify_verified_site_logs is False
    assert sales_caps.can_delete_audit_trails is False
    assert sales_caps.can_view_profit_margins is False


def test_financial_field_redaction_by_role() -> None:
    payload = {
        "unit_number": "A-301",
        "carpet_area_sqft": 1150,
        "buyer_sale_price": 7500000,
        "collected_amount": 2500000,
        "owner_profit_margin": 1800000,
    }

    owner_view = RBACService.redact_financial_fields(payload, _user(UserRole.OWNER))
    assert owner_view == payload

    po_view = RBACService.redact_financial_fields(payload, _user(UserRole.PROJECT_OWNER))
    assert po_view == payload

    sales_view = RBACService.redact_financial_fields(
        payload, _user(UserRole.ACCOUNTS_SALES)
    )
    assert "buyer_sale_price" in sales_view
    assert "collected_amount" in sales_view
    assert "owner_profit_margin" not in sales_view

    eng_view = RBACService.redact_financial_fields(
        payload, _user(UserRole.SITE_ENGINEER)
    )
    assert eng_view == {"unit_number": "A-301", "carpet_area_sqft": 1150}


def test_require_capability_raises_forbidden() -> None:
    with pytest.raises(HTTPException) as exc:
        RBACService.require_capability(
            _user(UserRole.ACCOUNTS_SALES), "can_modify_verified_site_logs"
        )
    assert exc.value.status_code == 403


def test_users_endpoint_enforces_owner_only() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)

        app.dependency_overrides[get_current_user] = lambda: _user(UserRole.SITE_ENGINEER)
        assert client.get("/api/v1/users").status_code == 403

        app.dependency_overrides[get_current_user] = lambda: _user(UserRole.ACCOUNTS_SALES)
        assert client.get("/api/v1/users").status_code == 403

        app.dependency_overrides[get_current_user] = lambda: _user(UserRole.PROJECT_OWNER)
        assert client.get("/api/v1/users").status_code == 403
    finally:
        app.dependency_overrides.clear()

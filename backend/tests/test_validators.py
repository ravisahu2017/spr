from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.core.validators import (
    normalize_indian_mobile,
    validate_optional_aadhaar_last4,
    validate_optional_email,
    validate_optional_gstin,
    validate_optional_ifsc,
    validate_optional_pan,
)
from app.api.deps import get_current_user
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.main import app
from app.models.auth import LoginRequest
from app.models.collection import BuyerKycUpsertRequest
from app.models.contractor import VendorContractorCreateRequest
from app.models.notification import NotificationDispatchRequest
from app.models.sales import CostSheetCreateRequest
from app.models.unit import UnitHoldRequest
from app.models.user import UserCreateRequest
from app.models.vendor import SupplierCreateRequest


def test_normalize_indian_mobile_accepts_and_normalizes_valid_formats() -> None:
    assert normalize_indian_mobile("9810200101") == "9810200101"
    assert normalize_indian_mobile("+91 98102-00101") == "9810200101"
    assert normalize_indian_mobile("09999000001") == "9999000001"
    assert normalize_indian_mobile("919876543210") == "9876543210"
    assert normalize_indian_mobile("6000000000") == "6000000000"


@pytest.mark.parametrize(
    "bad_phone",
    [
        "",
        "   ",
        "12345",
        "981020010",  # 9 digits
        "923123112312312312313",  # >10 digits
        "5810200101",  # starts with 5 (non-Indian mobile series)
        "1234567890",  # starts with 1
        "98102abc01",  # letters
        "+44 7700900077",
    ],
)
def test_normalize_indian_mobile_rejects_invalid_numbers(bad_phone: str) -> None:
    with pytest.raises(ValueError):
        normalize_indian_mobile(bad_phone)


def test_statutory_and_email_validators() -> None:
    assert validate_optional_email("  Buyer@Example.COM ") == "buyer@example.com"
    assert validate_optional_email("   ") is None
    with pytest.raises(ValueError):
        validate_optional_email("not-an-email")

    assert validate_optional_pan(" abcde1234f ") == "ABCDE1234F"
    assert validate_optional_pan("") is None
    with pytest.raises(ValueError):
        validate_optional_pan("ABC1234")

    assert validate_optional_gstin("09aajfs4321k1z8") == "09AAJFS4321K1Z8"
    with pytest.raises(ValueError):
        validate_optional_gstin("09AAJFS4321K")

    assert validate_optional_ifsc("hdfc0001245") == "HDFC0001245"
    with pytest.raises(ValueError):
        validate_optional_ifsc("HDFC1234567")

    assert validate_optional_aadhaar_last4("4321") == "4321"
    assert validate_optional_aadhaar_last4("XXXX-XXXX-4321") == "4321"
    with pytest.raises(ValueError):
        validate_optional_aadhaar_last4("432")
    with pytest.raises(ValueError):
        validate_optional_aadhaar_last4("12345")


def test_pydantic_schemas_reject_oversized_phone_and_bad_formats() -> None:
    oversized = "923123112312312312313"
    with pytest.raises(ValidationError):
        LoginRequest(phone=oversized, password="secret")

    with pytest.raises(ValidationError):
        UserCreateRequest(
            full_name="Test Staff",
            phone=oversized,
            role=UserRole.SITE_ENGINEER,
            password="password123",
        )

    with pytest.raises(ValidationError):
        VendorContractorCreateRequest(
            name="   ",
            vendor_type="Civil Contractor",
            phone="9810200101",
        )

    with pytest.raises(ValidationError):
        VendorContractorCreateRequest(
            name="Sunil Excavator",
            vendor_type="Civil Contractor",
            phone=oversized,
        )

    with pytest.raises(ValidationError):
        SupplierCreateRequest(
            name="Shree Cement",
            phone="9810200101",
            gst_number="BADGST",
        )

    with pytest.raises(ValidationError):
        BuyerKycUpsertRequest(
            unit_id=1,
            full_name="Rahul Sharma",
            phone="9810200101",
            co_applicant_phone="12345",
        )

    with pytest.raises(ValidationError):
        UnitHoldRequest(prospect_name="Rahul", prospect_phone="12345")

    with pytest.raises(ValidationError):
        CostSheetCreateRequest(prospect_phone="9810200101234")

    with pytest.raises(ValidationError):
        NotificationDispatchRequest(
            event_key="payment_receipt_issued",
            recipient_phone="98102",
        )

    # Empty phone on NotificationDispatchRequest stays allowed when target_role is used
    ok_notif = NotificationDispatchRequest(
        event_key="low_stock_alert",
        target_role=UserRole.OWNER,
        recipient_phone="",
    )
    assert ok_notif.recipient_phone == ""


def test_http_endpoints_return_422_for_invalid_phone_and_kyc_fields() -> None:
    owner = User(
        id=1,
        full_name="Rajesh Sharma",
        phone="9999000001",
        email="owner@spr.in",
        role=UserRole.OWNER.value,
        password_hash="x",
        assigned_project_ids=[],
        is_active=True,
    )
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_current_user] = lambda: owner
    client = TestClient(app)
    try:
        r_login = client.post(
            "/api/v1/auth/login",
            json={"phone": "923123112312312312313", "password": "x"},
        )
        assert r_login.status_code == 422

        r_contractor = client.post(
            "/api/v1/contractors/vendors",
            json={
                "name": "Sunil",
                "vendor_type": "Civil Contractor",
                "phone": "923123112312312312313",
            },
        )
        assert r_contractor.status_code == 422

        r_vendor = client.post(
            "/api/v1/vendors",
            json={
                "name": "Steel Traders",
                "phone": "9810200101",
                "bank_ifsc": "BADIFSC",
            },
        )
        assert r_vendor.status_code == 422

        r_buyer = client.post(
            "/api/v1/collections/projects/1/buyers",
            json={
                "unit_id": 1,
                "full_name": "Amit",
                "phone": "9810200101",
                "aadhaar_last4": "12",
            },
        )
        assert r_buyer.status_code == 422
    finally:
        app.dependency_overrides.clear()

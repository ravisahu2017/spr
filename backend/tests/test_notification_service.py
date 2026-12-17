from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.db.base import Base
from app.db.models.notification_log import NotificationDeliveryStatus
from app.db.models.notification_rule import NotificationChannelMode
from app.db.models.user import User, UserRole
from app.db.notification_seed_data import DEFAULT_NOTIFICATION_RULES
from app.db.session import get_db
from app.main import app
from app.models.notification import (
    NotificationDispatchRequest,
    NotificationRuleUpdateRequest,
)
from app.services.notification_providers import (
    MockSmsProvider,
    MockWhatsAppProvider,
    ProviderDeliveryResult,
    build_whatsapp_deeplink,
    normalize_indian_phone,
)
from app.services.notification_service import NotificationService


def _user(
    role: UserRole,
    user_id: int = 1,
    *,
    full_name: str = "Test Staff",
    phone: str | None = None,
    assigned_project_ids: list[int] | None = None,
) -> User:
    now = datetime.now(timezone.utc)
    return User(
        id=user_id,
        full_name=full_name,
        phone=phone or f"999900000{user_id}",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=assigned_project_ids or [],
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def _sqlite_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SessionLocal()


class _FailingWhatsAppProvider:
    def send(
        self, *, phone: str, message: str, template_id: str | None = None
    ) -> ProviderDeliveryResult:
        return ProviderDeliveryResult(
            success=False,
            provider_name="failing_wa",
            error_message="Meta 131026: WhatsApp number unreachable",
        )


class _FailingSmsProvider:
    def send(
        self, *, phone: str, message: str, template_id: str | None = None
    ) -> ProviderDeliveryResult:
        return ProviderDeliveryResult(
            success=False,
            provider_name="failing_sms",
            error_message="DLT gateway timeout",
        )


def test_seed_default_rules_and_idempotency() -> None:
    db = _sqlite_session()
    try:
        service = NotificationService(db)
        assert service.ensure_default_rules() == 31
        assert service.ensure_default_rules() == 0

        rules = service.list_rules(_user(UserRole.OWNER))
        assert len(rules) == len(DEFAULT_NOTIFICATION_RULES) == 31
        by_key = {r.event_key: r for r in rules}

        # Internal rules default to Portal User's WhatsApp
        assert by_key["staff_created"].default_mode == NotificationChannelMode.USER_WHATSAPP
        assert (
            by_key["milestone_100_verify"].default_mode
            == NotificationChannelMode.USER_WHATSAPP
        )
        # Buyer-facing official rules default to SPR WhatsApp with SMS fallback
        assert (
            by_key["demand_letter_issued"].default_mode
            == NotificationChannelMode.SPR_WHATSAPP_WITH_SMS_FALLBACK
        )
        assert (
            by_key["payment_receipt_issued"].default_mode
            == NotificationChannelMode.SPR_WHATSAPP_WITH_SMS_FALLBACK
        )
    finally:
        db.close()


def test_phone_normalization_and_user_whatsapp_deeplink_and_redaction() -> None:
    assert normalize_indian_phone("98765-43210") == "919876543210"
    assert normalize_indian_phone("09876543210") == "919876543210"
    assert normalize_indian_phone("+91 98765 43210") == "919876543210"
    link = build_whatsapp_deeplink("9876543210", "Hello SPR")
    assert link == "https://wa.me/919876543210?text=Hello%20SPR"

    db = _sqlite_session()
    try:
        service = NotificationService(db)
        res = service.dispatch(
            NotificationDispatchRequest(
                event_key="po_raised",
                recipient_name="Site Engineer",
                recipient_phone="9876543210",
                recipient_role="site_engineer",
                channel_mode=NotificationChannelMode.USER_WHATSAPP,
                custom_message="PO #01 Steel 5 MT @ ₹55,000 total ₹2,75,000",
            ),
            _user(UserRole.OWNER),
        )
        assert res.log.status == NotificationDeliveryStatus.OPENED_IN_USER_WHATSAPP
        assert res.whatsapp_url is not None
        assert res.whatsapp_url.startswith("https://wa.me/919876543210?text=")
        assert "₹55,000" not in res.log.message_text
        assert "[Restricted]" in res.log.message_text
    finally:
        db.close()


def test_spr_whatsapp_with_sms_fallback_and_both_failed() -> None:
    db = _sqlite_session()
    try:
        owner = _user(UserRole.OWNER)
        # Case 1: SPR WhatsApp fails -> automatic SMS fallback succeeds
        fallback_service = NotificationService(
            db,
            whatsapp_provider=_FailingWhatsAppProvider(),
            sms_provider=MockSmsProvider(),
        )
        res1 = fallback_service.dispatch(
            NotificationDispatchRequest(
                event_key="demand_letter_issued",
                recipient_name="Ankit Garg",
                recipient_phone="9811223344",
                recipient_role="buyer",
                context={
                    "demand_number": "DEM-SPR-IH-0001",
                    "project_name": "SPR Imperial Heights",
                    "unit_number": "A-101",
                    "milestone_label": "Slab Casting",
                    "demand_amount": "5,00,000",
                    "due_date": "30-Dec-2026",
                },
            ),
            owner,
        )
        assert res1.log.status == NotificationDeliveryStatus.FALLBACK_SMS_SENT
        assert res1.log.fallback_used is True
        assert "131026" in (res1.log.fallback_reason or "")
        assert res1.log.provider_message_id is not None

        # Case 2: Both WhatsApp & SMS fail -> FAILED status with combined error
        double_fail_service = NotificationService(
            db,
            whatsapp_provider=_FailingWhatsAppProvider(),
            sms_provider=_FailingSmsProvider(),
        )
        res2 = double_fail_service.dispatch(
            NotificationDispatchRequest(
                event_key="demand_letter_issued",
                recipient_name="Ankit Garg",
                recipient_phone="9811223344",
                custom_message="Test demand",
            ),
            owner,
        )
        assert res2.log.status == NotificationDeliveryStatus.FAILED
        assert res2.log.fallback_used is True
        assert "DLT gateway timeout" in (res2.log.error_message or "")

        # Resend via SMS override with working MockSmsProvider
        working_service = NotificationService(
            db, whatsapp_provider=MockWhatsAppProvider(), sms_provider=MockSmsProvider()
        )
        resent = working_service.resend_log(
            res2.log.id, owner, NotificationChannelMode.SMS
        )
        assert resent.log.status == NotificationDeliveryStatus.SENT
        assert resent.log.channel_mode == NotificationChannelMode.SMS
        assert resent.log.resent_from_log_id == res2.log.id
    finally:
        db.close()


def test_notification_rbac_site_engineer_and_accounts_permissions() -> None:
    db = _sqlite_session()
    try:
        owner = _user(UserRole.OWNER, 1)
        sales = _user(UserRole.ACCOUNTS_SALES, 2)
        engineer = _user(UserRole.SITE_ENGINEER, 3)

        service = NotificationService(db)
        service.ensure_default_rules()

        # Engineer blocked from viewing rules & dispatching financial events
        with pytest.raises(HTTPException) as exc:
            service.list_rules(engineer)
        assert exc.value.status_code == 403

        with pytest.raises(HTTPException) as fin_exc:
            service.dispatch(
                NotificationDispatchRequest(
                    event_key="cost_sheet_shared",
                    recipient_name="Buyer",
                    recipient_phone="9811001100",
                    custom_message="Total ₹90L",
                ),
                engineer,
            )
        assert fin_exc.value.status_code == 403

        # Sales blocked from updating rules (Owner only)
        rules = service.list_rules(sales)
        with pytest.raises(HTTPException) as rule_exc:
            service.update_rule(
                rules[0].id,
                NotificationRuleUpdateRequest(is_enabled=False),
                sales,
            )
        assert rule_exc.value.status_code == 403

        # Dispatch 1 site event & 1 financial event
        service.dispatch(
            NotificationDispatchRequest(
                event_key="low_stock_alert",
                recipient_name="Owner",
                recipient_phone="9999000001",
                custom_message="Low cement stock",
            ),
            engineer,
        )
        fin_res = service.dispatch(
            NotificationDispatchRequest(
                event_key="payment_receipt_issued",
                recipient_name="Ankit Garg",
                recipient_phone="9811223344",
                custom_message="Received ₹5,00,000",
            ),
            sales,
        )

        # Engineer only sees non-financial log; cannot resend financial log
        eng_logs = service.list_logs(engineer)
        assert len(eng_logs) == 1
        assert eng_logs[0].event_key == "low_stock_alert"

        owner_logs = service.list_logs(owner)
        assert len(owner_logs) == 2

        with pytest.raises(HTTPException) as resend_exc:
            service.resend_log(fin_res.log.id, engineer)
        assert resend_exc.value.status_code == 403
    finally:
        db.close()


def test_notification_endpoints_http_rbac_and_dispatch() -> None:
    db = _sqlite_session()
    owner = _user(UserRole.OWNER, 1)
    sales = _user(UserRole.ACCOUNTS_SALES, 2)
    engineer = _user(UserRole.SITE_ENGINEER, 3)
    active = {"user": engineer}

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: active["user"]
    try:
        client = TestClient(app)

        # Site engineer gets 403 on /board and /rules
        assert client.get("/api/v1/notifications/board").status_code == 403
        assert client.get("/api/v1/notifications/rules").status_code == 403

        # Accounts & Sales can read /rules and /board, cannot PATCH /rules/{id}
        active["user"] = sales
        board_res = client.get("/api/v1/notifications/board")
        assert board_res.status_code == 200
        assert len(board_res.json()["rules"]) == 31
        rule_id = board_res.json()["rules"][0]["id"]
        assert (
            client.patch(
                f"/api/v1/notifications/rules/{rule_id}",
                json={"is_enabled": False},
            ).status_code
            == 403
        )

        # Owner can update rules & dispatch across modes
        active["user"] = owner
        patch_res = client.patch(
            f"/api/v1/notifications/rules/{rule_id}",
            json={"default_mode": "sms", "sms_dlt_template_id": "DLT-NEW-01"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["default_mode"] == "sms"

        disp = client.post(
            "/api/v1/notifications/dispatch",
            json={
                "event_key": "staff_created",
                "recipient_name": "Ramesh Kumar",
                "recipient_phone": "9999000002",
                "channel_mode": "user_whatsapp",
                "context": {"role_label": "Site Engineer"},
            },
        )
        assert disp.status_code == 201
        assert disp.json()["whatsapp_url"].startswith("https://wa.me/919999000002?text=")
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_internal_recipient_targeting_and_project_owner_fallback() -> None:
    db = _sqlite_session()
    try:
        owner = _user(UserRole.OWNER, 1, full_name="Ravi Owner", phone="9810000001")
        sales = _user(
            UserRole.ACCOUNTS_SALES, 2, full_name="Neha Accounts", phone="9810000002"
        )
        po_proj1 = _user(
            UserRole.PROJECT_OWNER,
            3,
            full_name="Amit ProjectOwner",
            phone="9810000003",
            assigned_project_ids=[1],
        )
        eng_proj1 = _user(
            UserRole.SITE_ENGINEER,
            4,
            full_name="Suresh Engineer",
            phone="9810000004",
            assigned_project_ids=[1],
        )
        db.add_all([owner, sales, po_proj1, eng_proj1])
        db.commit()

        service = NotificationService(db)
        service.ensure_default_rules()

        # Project 1 has an assigned Project Owner -> resolves to Amit ProjectOwner
        groups_p1 = {
            g.role: g for g in service.resolve_internal_recipients(1, sales)
        }
        assert groups_p1[UserRole.PROJECT_OWNER].fallback_to_owner is False
        assert groups_p1[UserRole.PROJECT_OWNER].candidates[0].full_name == "Amit ProjectOwner"
        assert groups_p1[UserRole.SITE_ENGINEER].candidates[0].full_name == "Suresh Engineer"

        # Project 2 has NO assigned Project Owner -> falls back to active Owner
        groups_p2 = {
            g.role: g for g in service.resolve_internal_recipients(2, sales)
        }
        assert groups_p2[UserRole.PROJECT_OWNER].fallback_to_owner is True
        assert groups_p2[UserRole.PROJECT_OWNER].candidates[0].full_name == "Ravi Owner"
        assert groups_p2[UserRole.PROJECT_OWNER].candidates[0].resolved_from_fallback is True

        # Dispatch targeting project_owner on Project 2 delivers to Owner fallback
        fallback_res = service.dispatch(
            NotificationDispatchRequest(
                event_key="milestone_100_verify",
                project_id=2,
                recipient_name="",
                recipient_phone="",
                target_role=UserRole.PROJECT_OWNER,
                channel_mode=NotificationChannelMode.USER_WHATSAPP,
                custom_message="Floor 2 slab 100% completed",
            ),
            sales,
        )
        assert fallback_res.log.recipient_name == "Ravi Owner"
        assert fallback_res.log.recipient_phone == "919810000001"
        assert fallback_res.log.recipient_role == "owner"

        # Dispatch targeting project_owner on Project 1 delivers to Amit ProjectOwner
        assigned_res = service.dispatch(
            NotificationDispatchRequest(
                event_key="milestone_100_verify",
                project_id=1,
                recipient_name="",
                recipient_phone="",
                target_role=UserRole.PROJECT_OWNER,
                channel_mode=NotificationChannelMode.USER_WHATSAPP,
                custom_message="Floor 1 slab 100% completed",
            ),
            eng_proj1,
        )
        assert assigned_res.log.recipient_name == "Amit ProjectOwner"
        assert assigned_res.log.recipient_phone == "919810000003"

        # Project Owner log scoping: sees Project 1 logs only, cannot edit global rules
        po_logs = service.list_logs(po_proj1)
        assert len(po_logs) == 1
        assert po_logs[0].project_id == 1

        rules = service.list_rules(owner)
        milestone_rule = next(r for r in rules if r.event_key == "milestone_100_verify")
        with pytest.raises(HTTPException) as po_rule_exc:
            service.update_rule(
                milestone_rule.id,
                NotificationRuleUpdateRequest(is_enabled=False),
                po_proj1,
            )
        assert po_rule_exc.value.status_code == 403

        # User WhatsApp rules accept 1 role and reject multiple roles; SPR WhatsApp accepts multiple
        with pytest.raises(HTTPException) as multi_exc:
            service.update_rule(
                milestone_rule.id,
                NotificationRuleUpdateRequest(
                    default_recipient_roles=[UserRole.OWNER, UserRole.PROJECT_OWNER]
                ),
                owner,
            )
        assert multi_exc.value.status_code == 400

        updated = service.update_rule(
            milestone_rule.id,
            NotificationRuleUpdateRequest(
                default_mode=NotificationChannelMode.SPR_WHATSAPP_WITH_SMS_FALLBACK,
                default_recipient_roles=[
                    UserRole.PROJECT_OWNER,
                    UserRole.ACCOUNTS_SALES,
                ],
            ),
            owner,
        )
        assert updated.default_recipient_roles == ["project_owner", "accounts_sales"]
    finally:
        db.close()


def test_customer_buyer_messages_forbid_user_whatsapp() -> None:
    db = _sqlite_session()
    try:
        owner = _user(UserRole.OWNER, 1, full_name="Ravi Owner", phone="9810000001")
        sales = _user(UserRole.ACCOUNTS_SALES, 2, full_name="Neha Sales", phone="9810000002")
        service = NotificationService(
            db, whatsapp_provider=MockWhatsAppProvider(), sms_provider=MockSmsProvider()
        )
        service.ensure_default_rules()

        # Real customer (buyer) dispatch rejects USER_WHATSAPP
        with pytest.raises(HTTPException) as cust_exc:
            service.dispatch(
                NotificationDispatchRequest(
                    event_key="customer_sales_update",
                    recipient_name="Rohit Sharma",
                    recipient_phone="9811223344",
                    recipient_role="buyer",
                    channel_mode=NotificationChannelMode.USER_WHATSAPP,
                    custom_message="Unit A-101 pricing quote attached.",
                ),
                sales,
            )
        assert cust_exc.value.status_code == 400

        # Non-buyer event with recipient_role="buyer" also rejects USER_WHATSAPP
        with pytest.raises(HTTPException) as role_exc:
            service.dispatch(
                NotificationDispatchRequest(
                    event_key="internal_team_notice",
                    recipient_name="Prospect Lead",
                    recipient_phone="9811223344",
                    recipient_role="prospect",
                    channel_mode=NotificationChannelMode.USER_WHATSAPP,
                    custom_message="Site visit scheduled.",
                ),
                sales,
            )
        assert role_exc.value.status_code == 400

        # Official SPR WhatsApp succeeds & resend to USER_WHATSAPP is blocked
        ok = service.dispatch(
            NotificationDispatchRequest(
                event_key="customer_sales_update",
                recipient_name="Rohit Sharma",
                recipient_phone="9811223344",
                recipient_role="buyer",
                channel_mode=NotificationChannelMode.SPR_WHATSAPP_WITH_SMS_FALLBACK,
                custom_message="Thank you for visiting SPR Imperial Heights!",
            ),
            sales,
        )
        assert ok.log.status == NotificationDeliveryStatus.SENT
        with pytest.raises(HTTPException) as resend_exc:
            service.resend_log(ok.log.id, sales, NotificationChannelMode.USER_WHATSAPP)
        assert resend_exc.value.status_code == 400

        # Buyer rule cannot be switched to USER_WHATSAPP by Owner
        buyer_rule = next(
            r for r in service.list_rules(owner) if r.event_key == "cost_sheet_shared"
        )
        with pytest.raises(HTTPException) as rule_exc:
            service.update_rule(
                buyer_rule.id,
                NotificationRuleUpdateRequest(
                    default_mode=NotificationChannelMode.USER_WHATSAPP
                ),
                owner,
            )
        assert rule_exc.value.status_code == 400

        # Internal team custom notice continues supporting USER_WHATSAPP
        internal_res = service.dispatch(
            NotificationDispatchRequest(
                event_key="internal_team_notice",
                recipient_name="Ravi Owner",
                recipient_phone="9810000001",
                recipient_role="owner",
                channel_mode=NotificationChannelMode.USER_WHATSAPP,
                custom_message="Please review Unit A-102 token hold.",
            ),
            sales,
        )
        assert internal_res.log.status == NotificationDeliveryStatus.OPENED_IN_USER_WHATSAPP
        assert internal_res.whatsapp_url is not None
    finally:
        db.close()

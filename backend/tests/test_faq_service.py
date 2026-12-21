from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.faq_seed_data import DEFAULT_FAQ_ITEMS
from app.db.models.faq_item import FaqItem, FaqModule
from app.db.models.user import User, UserRole
from app.db.repositories.faq_item_repository import FaqItemRepository
from app.db.session import get_db
from app.main import app
from app.models.faq import FaqItemCreateRequest, FaqItemUpdateRequest
from app.services.faq_service import FaqService, is_route_allowed

RESTRICTED_FOR_ENGINEER = ("/contractors", "/vendors", "/inventory-sales", "/collections", "/documents", "/notifications", "/masters", "/users")


def _user(role: UserRole) -> User:
    now = datetime.now(timezone.utc)
    return User(
        id=1,
        full_name="Test Staff",
        phone="9999000001",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def _faq(
    faq_id: int,
    question: str,
    module: FaqModule,
    roles: list[str],
    route: str | None = None,
    keywords: str | None = None,
    is_active: bool = True,
) -> FaqItem:
    return FaqItem(
        id=faq_id,
        question=question,
        answer_summary="Short answer text.",
        steps=["Step one", "Step two"],
        module=module.value,
        target_roles=roles,
        action_label="Go" if route else None,
        action_route=route,
        keywords=keywords,
        sort_order=10,
        is_active=is_active,
        updated_at=datetime.now(timezone.utc),
    )


def _catalog() -> list[FaqItem]:
    return [
        _faq(1, "How do I record a Gate GRN?", FaqModule.INVENTORY, ["owner", "site_engineer"], "/inventory", "grn challan"),
        _faq(2, "How do I place a unit on hold?", FaqModule.UNIT_SALES, ["owner", "accounts_sales"], "/inventory-sales", "hold token"),
        _faq(3, "How do I add staff?", FaqModule.STAFF, ["owner"], "/users"),
        _faq(4, "Engineer-tagged guide linking to vendors", FaqModule.ACCOUNT, ["site_engineer"], "/vendors"),
    ]


def test_route_access_map() -> None:
    for route in RESTRICTED_FOR_ENGINEER:
        assert not is_route_allowed(UserRole.SITE_ENGINEER, route)
        assert is_route_allowed(UserRole.OWNER, route)
    assert is_route_allowed(UserRole.SITE_ENGINEER, "/construction")
    assert is_route_allowed(UserRole.SITE_ENGINEER, "/inventory?projectId=2")
    assert not is_route_allowed(UserRole.SITE_ENGINEER, "/inventory-sales")
    assert not is_route_allowed(UserRole.ACCOUNTS_SALES, "/users")
    assert not is_route_allowed(UserRole.ACCOUNTS_SALES, "/masters")
    assert is_route_allowed(UserRole.OWNER, "/masters")
    assert is_route_allowed(UserRole.ACCOUNTS_SALES, "/notifications")
    assert is_route_allowed(UserRole.ACCOUNTS_SALES, "/inventory-sales")
    assert is_route_allowed(UserRole.PROJECT_OWNER, "/projects")
    assert is_route_allowed(UserRole.PROJECT_OWNER, "/notifications")
    assert is_route_allowed(UserRole.PROJECT_OWNER, "/documents")
    assert not is_route_allowed(UserRole.PROJECT_OWNER, "/users")
    assert not is_route_allowed(UserRole.PROJECT_OWNER, "/masters")


def test_default_seed_never_links_roles_to_restricted_routes() -> None:
    questions = [str(item["question"]) for item in DEFAULT_FAQ_ITEMS]
    assert len(questions) == len(set(questions))
    for item in DEFAULT_FAQ_ITEMS:
        for role in item["target_roles"]:
            assert is_route_allowed(UserRole(role), item.get("action_route")), item["question"]


def _spec_to_item(faq_id: int, spec: dict[str, object], created_by_user_id: int | None = None) -> FaqItem:
    return FaqItem(
        id=faq_id,
        question=str(spec["question"]),
        answer_summary=str(spec["answer_summary"]),
        steps=list(spec["steps"]),
        module=str(spec["module"]),
        target_roles=sorted({str(r) for r in spec["target_roles"]}),
        action_label=spec.get("action_label"),
        action_route=spec.get("action_route"),
        keywords=spec.get("keywords"),
        sort_order=int(spec.get("sort_order", 100)),
        is_active=True,
        created_by_user_id=created_by_user_id,
        updated_at=datetime.now(timezone.utc),
    )


def test_ensure_default_faqs_is_idempotent() -> None:
    db = MagicMock()
    service = FaqService(db)
    service.faqs.get_by_question = MagicMock(return_value=None)
    service.faqs.create_many = MagicMock(side_effect=lambda items: items)
    service.faqs.update = MagicMock()
    assert service.ensure_default_faqs() == len(DEFAULT_FAQ_ITEMS)
    service.faqs.update.assert_not_called()

    by_question = {
        str(spec["question"]): _spec_to_item(idx + 1, spec)
        for idx, spec in enumerate(DEFAULT_FAQ_ITEMS)
    }
    service.faqs.get_by_question = MagicMock(side_effect=lambda q: by_question.get(q))
    assert service.ensure_default_faqs() == 0
    service.faqs.update.assert_not_called()


def test_ensure_default_faqs_syncs_stale_system_rows_and_preserves_owner_sops() -> None:
    db = MagicMock()
    service = FaqService(db)
    stale_spec = DEFAULT_FAQ_ITEMS[0]
    owner_spec = DEFAULT_FAQ_ITEMS[1]

    by_question = {
        str(spec["question"]): _spec_to_item(idx + 1, spec)
        for idx, spec in enumerate(DEFAULT_FAQ_ITEMS)
    }
    by_question[str(stale_spec["question"])].answer_summary = "Outdated summary text."
    by_question[str(owner_spec["question"])] = _spec_to_item(
        99, owner_spec, created_by_user_id=1
    )
    by_question[str(owner_spec["question"])].answer_summary = "Custom Owner SOP text."

    service.faqs.get_by_question = MagicMock(side_effect=lambda q: by_question.get(q))
    service.faqs.create_many = MagicMock(side_effect=lambda items: items)
    service.faqs.update = MagicMock(side_effect=lambda item, updates: item)

    assert service.ensure_default_faqs() == 1
    service.faqs.update.assert_called_once()
    updated_item, updates = service.faqs.update.call_args[0]
    assert updated_item.question == str(stale_spec["question"])
    assert updates["answer_summary"] == str(stale_spec["answer_summary"])


def test_default_seed_covers_sprint2_and_live_ui_labels() -> None:
    by_module: dict[str, list[dict[str, object]]] = {}
    for item in DEFAULT_FAQ_ITEMS:
        by_module.setdefault(str(item["module"]), []).append(item)

    assert len(by_module.get(FaqModule.COLLECTIONS.value, [])) >= 4
    assert len(by_module.get(FaqModule.DOCUMENTS.value, [])) >= 3
    assert any(
        "price sheet" in str(i["question"]).lower()
        for i in by_module.get(FaqModule.UNIT_SALES.value, [])
    )
    assert any(
        "payment plan" in str(i["question"]).lower()
        for i in by_module.get(FaqModule.UNIT_SALES.value, [])
    )
    assert any(
        UserRole.ACCOUNTS_SALES.value in list(i["target_roles"])
        for i in by_module.get(FaqModule.CONSTRUCTION.value, [])
    )
    assert any(
        "active project" in str(i["question"]).lower()
        for i in by_module.get(FaqModule.ACCOUNT.value, [])
    )
    assert any(
        "question-mark" in str(i["question"]).lower()
        for i in by_module.get(FaqModule.ACCOUNT.value, [])
    )
    assert any(
        i.get("action_route") == "/masters" and list(i["target_roles"]) == [UserRole.OWNER.value]
        for i in by_module.get(FaqModule.ACCOUNT.value, [])
    )
    assert any(
        i.get("action_route") == "/notifications"
        for i in by_module.get(FaqModule.ACCOUNT.value, [])
    )
    dashboard_items = [
        i for i in by_module.get(FaqModule.ACCOUNT.value, []) if i.get("action_route") == "/dashboard"
    ]
    assert len(dashboard_items) >= 3  # Owner overview, role overview, sign-in guide

    all_text = " ".join(
        f"{i['question']} {i['answer_summary']} {' '.join(i['steps'])}"
        for i in DEFAULT_FAQ_ITEMS
    )
    for expected_label in (
        "Add Staff Member",
        "Staff & Roles",
        "Settings & Lists",
        "Active Project",
        "Deactivate",
        "Gate Received (GRN)",
        "Needs Check",
        "Approve",
        "Report Issue",
        "Order Material (PO)",
        "Work Orders & Bills",
        "Pay Contractor",
        "Supplier List",
        "Bills (Order + Gate Check)",
        "Add Supplier Bill / Advance",
    ):
        assert expected_label in all_text, f"Missing live UI label: {expected_label}"

    for stale_text in (
        "Click Add Staff.",
        "Pending Verification",
        "choose Record Payment",
        "Assign projects for Site Engineers",
        "and select the project.",
        "select the project,",
        "Staff & RBAC",
        "Sprint 1",
        "Sprint 2",
        "Sprint 3",
        "Unit Sales Matrix",
        "Buyer Collections",
        "Master Data",
    ):
        assert stale_text not in all_text, f"Stale UI label still present: {stale_text}"

    # Verify full catalog filtering via FaqService for all 3 roles
    seeded_rows = [
        _spec_to_item(idx + 1, spec) for idx, spec in enumerate(DEFAULT_FAQ_ITEMS)
    ]
    service = FaqService(MagicMock())
    service.faqs.count_all = MagicMock(return_value=len(seeded_rows))
    service.faqs.list_all = MagicMock(return_value=seeded_rows)

    engineer_visible = service.list_for_user(_user(UserRole.SITE_ENGINEER))
    assert all(
        (item.action_route or "").split("?", 1)[0] not in RESTRICTED_FOR_ENGINEER
        for item in engineer_visible
    )
    assert not any(
        item.module in {FaqModule.COLLECTIONS, FaqModule.DOCUMENTS, FaqModule.UNIT_SALES, FaqModule.CONTRACTORS, FaqModule.VENDORS, FaqModule.STAFF}
        for item in engineer_visible
    )

    sales_visible = service.list_for_user(_user(UserRole.ACCOUNTS_SALES))
    sales_modules = {item.module for item in sales_visible}
    assert {
        FaqModule.CONSTRUCTION,
        FaqModule.UNIT_SALES,
        FaqModule.COLLECTIONS,
        FaqModule.DOCUMENTS,
    }.issubset(sales_modules)
    assert FaqModule.STAFF not in sales_modules

    owner_visible = service.list_for_user(_user(UserRole.OWNER))
    assert service.list_for_user(_user(UserRole.OWNER), query="demand letter")
    assert service.list_for_user(_user(UserRole.OWNER), query="cost sheet")
    assert service.list_for_user(_user(UserRole.OWNER), query="legal")
    assert {FaqModule.COLLECTIONS, FaqModule.DOCUMENTS}.issubset({i.module for i in owner_visible})


def test_list_filters_by_role_search_and_module() -> None:
    db = MagicMock()
    service = FaqService(db)
    service.faqs.count_all = MagicMock(return_value=4)
    service.faqs.list_all = MagicMock(return_value=_catalog())

    engineer_items = service.list_for_user(_user(UserRole.SITE_ENGINEER))
    assert {i.id for i in engineer_items} == {1, 4}
    for item in engineer_items:
        assert item.action_route not in RESTRICTED_FOR_ENGINEER
    assert next(i for i in engineer_items if i.id == 4).action_route is None

    sales_items = service.list_for_user(_user(UserRole.ACCOUNTS_SALES))
    assert {i.id for i in sales_items} == {2}

    owner_items = service.list_for_user(_user(UserRole.OWNER))
    assert len(owner_items) == 4

    assert [i.id for i in service.list_for_user(_user(UserRole.OWNER), query="challan")] == [1]
    assert [i.id for i in service.list_for_user(_user(UserRole.OWNER), module=FaqModule.STAFF)] == [3]


def test_list_lazily_seeds_empty_catalog_and_hides_inactive_for_non_owner() -> None:
    db = MagicMock()
    service = FaqService(db)
    service.faqs.count_all = MagicMock(return_value=0)
    service.ensure_default_faqs = MagicMock(return_value=5)
    service.faqs.list_all = MagicMock(return_value=[])

    service.list_for_user(_user(UserRole.ACCOUNTS_SALES), include_inactive=True)
    service.ensure_default_faqs.assert_called_once()
    service.faqs.list_all.assert_called_with(active_only=True)

    service.list_for_user(_user(UserRole.OWNER), include_inactive=True)
    service.faqs.list_all.assert_called_with(active_only=False)


def test_owner_only_create_update_and_duplicate_guard() -> None:
    db = MagicMock()
    service = FaqService(db)
    payload = FaqItemCreateRequest(
        question="How do we handle cement returns?",
        answer_summary="Return damaged bags with a debit note.",
        steps=["  Flag the GRN ", "", "Raise a debit note"],
        module=FaqModule.INVENTORY,
        target_roles=[UserRole.OWNER, UserRole.ACCOUNTS_SALES],
        action_route="/inventory",
    )
    assert payload.steps == ["Flag the GRN", "Raise a debit note"]

    for role in (UserRole.SITE_ENGINEER, UserRole.ACCOUNTS_SALES):
        with pytest.raises(HTTPException) as exc:
            service.create_faq(payload, _user(role))
        assert exc.value.status_code == 403
        with pytest.raises(HTTPException) as exc:
            service.update_faq(1, FaqItemUpdateRequest(is_active=False), _user(role))
        assert exc.value.status_code == 403

    service.faqs.get_by_question = MagicMock(return_value=_catalog()[0])
    with pytest.raises(HTTPException) as dup:
        service.create_faq(payload, _user(UserRole.OWNER))
    assert dup.value.status_code == 409

    service.faqs.get_by_question = MagicMock(return_value=None)
    service.faqs.create = MagicMock(side_effect=lambda item: item)
    created = service.create_faq(payload, _user(UserRole.OWNER))
    assert created.target_roles == ["accounts_sales", "owner"]
    assert created.created_by_user_id == 1

    existing = _catalog()[2]
    service.faqs.get = MagicMock(return_value=existing)
    service.faqs.update = MagicMock(side_effect=lambda item, updates: updates)
    updates = service.update_faq(3, FaqItemUpdateRequest(is_active=False, action_route=None), _user(UserRole.OWNER))
    assert updates == {"is_active": False, "action_route": None}


def test_external_action_route_rejected() -> None:
    with pytest.raises(ValueError):
        FaqItemCreateRequest(
            question="External link test question",
            answer_summary="Should be rejected.",
            module=FaqModule.ACCOUNT,
            target_roles=[UserRole.OWNER],
            action_route="https://evil.example.com",
        )


def test_faq_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [3, _catalog()[0]]
    mock_db.scalars.return_value.all.return_value = _catalog()
    repo = FaqItemRepository(mock_db)
    assert repo.count_all() == 3
    assert repo.get_by_question("How do I record a Gate GRN?") is not None
    assert len(repo.list_all()) == 4
    assert repo.create_many([]) == []
    mock_db.add_all.assert_not_called()


def test_faq_endpoints_enforce_owner_mutations() -> None:
    db = MagicMock()
    app.dependency_overrides[get_current_user] = lambda: _user(UserRole.SITE_ENGINEER)
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        body = {
            "question": "Engineer trying to add FAQ",
            "answer_summary": "Should be forbidden.",
            "module": "construction",
            "target_roles": ["site_engineer"],
        }
        assert client.post("/api/v1/faqs", json=body).status_code == 403
        assert client.patch("/api/v1/faqs/1", json={"is_active": False}).status_code == 403
    finally:
        app.dependency_overrides.clear()

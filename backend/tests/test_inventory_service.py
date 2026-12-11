from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.boq_budget import BOQBudget
from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.models.material import Material
from app.db.models.material_consumption import MaterialConsumption
from app.db.models.project import Project, ProjectStatus
from app.db.models.purchase_order import POStatus, PurchaseOrder
from app.db.models.user import User, UserRole
from app.db.models.vendor_contractor import VendorContractor, VendorType
from app.db.session import get_db
from app.main import app
from app.models.inventory import (
    GRNVerifyRequest,
    MaterialConsumptionCreateRequest,
    PurchaseOrderCreateRequest,
)
from app.services.inventory_service import InventoryService
from app.services.storage_service import LocalStorageService


def _user(role: UserRole) -> User:
    return User(
        id=1,
        full_name="Staff Member",
        phone="9999000001",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def _project() -> Project:
    return Project(
        id=1,
        name="SPR Imperial Heights",
        code="SPR-IH",
        plot_address="Indirapuram, Ghaziabad",
        total_plot_area_sqft=18500.0,
        total_floors=5,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
    )


def _material() -> Material:
    return Material(
        id=1,
        code="MAT-CEM-PPC",
        name="Cement (PPC 50kg Bag)",
        category="Cement",
        unit="bags",
        default_reorder_level=150.0,
        is_active=True,
    )


def test_create_po_rbac_and_numbering() -> None:
    mock_db = MagicMock()
    service = InventoryService(mock_db)
    service.projects = MagicMock()
    service.materials = MagicMock()
    service.pos = MagicMock()
    service.vendors = MagicMock()

    payload = PurchaseOrderCreateRequest(
        material_id=1,
        vendor_id=2,
        ordered_quantity=500,
        unit_rate=395,
    )

    with pytest.raises(HTTPException) as exc:
        service.create_purchase_order(1, payload, _user(UserRole.SITE_ENGINEER))
    assert exc.value.status_code == 403

    service.projects.get.return_value = _project()
    service.materials.get.return_value = _material()

    # Reject non-supplier contractor for PO
    service.vendors.get.return_value = VendorContractor(
        id=2,
        name="Shree Balaji Civil Works",
        vendor_type=VendorType.CIVIL_CONTRACTOR.value,
        phone="9810200101",
        city="Ghaziabad",
        is_active=True,
    )
    with pytest.raises(HTTPException) as exc_non_supplier:
        service.create_purchase_order(1, payload, _user(UserRole.ACCOUNTS_SALES))
    assert exc_non_supplier.value.status_code == 400

    # Accept active material supplier
    service.vendors.get.return_value = VendorContractor(
        id=2,
        name="Noida-GZB Traders",
        vendor_type=VendorType.MATERIAL_SUPPLIER.value,
        phone="9810200102",
        city="Ghaziabad",
        is_active=True,
    )
    service.pos.count_for_project.return_value = 2
    service.pos.create.side_effect = lambda po: setattr(po, "id", 15) or po
    service.pos.get_with_relations.return_value = None

    created = service.create_purchase_order(1, payload, _user(UserRole.ACCOUNTS_SALES))
    assert created.po_number == "PO-SPR-IH-0003"
    assert created.status == POStatus.ORDERED.value
    assert created.vendor_id == 2
    assert created.vendor_name == "Noida-GZB Traders"


def test_record_grn_requires_photo_and_updates_po_status(
    local_storage: LocalStorageService,
) -> None:
    mock_db = MagicMock()
    service = InventoryService(mock_db)
    service.projects = MagicMock()
    service.materials = MagicMock()
    service.pos = MagicMock()
    service.grns = MagicMock()

    service.projects.get.return_value = _project()
    service.materials.get.return_value = _material()
    po = PurchaseOrder(
        id=10,
        po_number="PO-SPR-IH-0001",
        project_id=1,
        material_id=1,
        vendor_name="Vendor",
        ordered_quantity=500,
        unit_rate=390,
        status=POStatus.ORDERED.value,
        created_by_user_id=1,
    )
    service.pos.get.return_value = po
    service.grns.count_for_project.return_value = 0
    service.grns.create.side_effect = lambda g: setattr(g, "id", 21) or g
    service.grns.sum_for_po.return_value = 300.0

    with pytest.raises(HTTPException) as exc_bad_photo:
        service.record_grn(
            project_id=1,
            material_id=1,
            received_quantity=300,
            challan_number="CH-101",
            vehicle_number="UP14AB1234",
            purchase_order_id=10,
            notes=None,
            filename="slip.pdf",
            content_type="application/pdf",
            photo_bytes=b"%PDF",
            user=_user(UserRole.SITE_ENGINEER),
            storage=local_storage,
        )
    assert exc_bad_photo.value.status_code == 400

    grn = service.record_grn(
        project_id=1,
        material_id=1,
        received_quantity=300,
        challan_number="CH-101",
        vehicle_number="up14ab1234",
        purchase_order_id=10,
        notes="Gate 1 receipt",
        filename="challan.jpg",
        content_type="image/jpeg",
        photo_bytes=b"jpeg-bytes",
        user=_user(UserRole.SITE_ENGINEER),
        storage=local_storage,
    )
    assert grn.grn_number == "GRN-SPR-IH-0001"
    assert grn.vehicle_number == "UP14AB1234"
    assert local_storage.exists(grn.challan_photo_storage_key)
    service.pos.update.assert_called_with(po, {"status": POStatus.PARTIALLY_RECEIVED.value})


def test_verify_grn_rbac_and_consumption_anti_pilferage_guard() -> None:
    mock_db = MagicMock()
    service = InventoryService(mock_db)
    service.projects = MagicMock()
    service.materials = MagicMock()
    service.grns = MagicMock()
    service.consumptions = MagicMock()

    with pytest.raises(HTTPException) as exc_verify:
        service.verify_grn(
            1,
            GRNVerifyRequest(verification_status=GRNVerificationStatus.VERIFIED),
            _user(UserRole.SITE_ENGINEER),
        )
    assert exc_verify.value.status_code == 403

    service.projects.get.return_value = _project()
    service.materials.get.return_value = _material()
    service.grns.sum_received_for_material.return_value = 200.0
    service.consumptions.sum_consumed_for_material.return_value = 150.0

    # Available stock is 50 bags; consuming 80 must be rejected
    with pytest.raises(HTTPException) as exc_stock:
        service.log_consumption(
            1,
            MaterialConsumptionCreateRequest(
                material_id=1,
                consumption_date=date.today(),
                quantity_consumed=80,
            ),
            _user(UserRole.SITE_ENGINEER),
        )
    assert exc_stock.value.status_code == 400
    assert "Insufficient site stock" in exc_stock.value.detail

    # Accounts/Sales cannot log site consumption
    with pytest.raises(HTTPException) as exc_sales:
        service.log_consumption(
            1,
            MaterialConsumptionCreateRequest(
                material_id=1,
                consumption_date=date.today(),
                quantity_consumed=20,
            ),
            _user(UserRole.ACCOUNTS_SALES),
        )
    assert exc_sales.value.status_code == 403


def test_inventory_board_computes_alerts_and_redacts_rates_for_engineer() -> None:
    mock_db = MagicMock()
    service = InventoryService(mock_db)
    service.projects = MagicMock()
    service.materials = MagicMock()
    service.boqs = MagicMock()
    service.pos = MagicMock()
    service.grns = MagicMock()
    service.consumptions = MagicMock()

    mat = _material()
    service.projects.get.return_value = _project()
    service.materials.list_active.return_value = [mat]
    service.boqs.list_for_project.return_value = [
        BOQBudget(
            id=1,
            project_id=1,
            material_id=1,
            estimated_quantity=400.0,
            estimated_unit_rate=395.0,
            low_stock_threshold=150.0,
        )
    ]
    now = datetime.now(timezone.utc)
    service.pos.list_for_project.return_value = [
        PurchaseOrder(
            id=1,
            po_number="PO-SPR-IH-0001",
            project_id=1,
            material_id=1,
            vendor_name="Vendor",
            ordered_quantity=500.0,
            unit_rate=390.0,
            status=POStatus.RECEIVED.value,
            created_by_user_id=1,
            material=mat,
            created_at=now,
        )
    ]
    service.grns.list_for_project.return_value = [
        GoodsReceiptNote(
            id=1,
            grn_number="GRN-SPR-IH-0001",
            project_id=1,
            material_id=1,
            received_quantity=500.0,
            challan_number="CH-1",
            challan_photo_storage_key="k.jpg",
            challan_photo_filename="k.jpg",
            challan_photo_content_type="image/jpeg",
            received_by_user_id=1,
            received_at=now,
            verification_status=GRNVerificationStatus.VERIFIED.value,
            material=mat,
        )
    ]
    service.consumptions.list_for_project.return_value = [
        MaterialConsumption(
            id=1,
            project_id=1,
            material_id=1,
            consumption_date=date.today(),
            quantity_consumed=420.0,
            logged_by_user_id=1,
            material=mat,
            created_at=now,
        )
    ]
    service.grns.sum_by_material.return_value = {1: 500.0}
    service.consumptions.sum_by_material.return_value = {1: 420.0}

    eng_board = service.get_project_inventory_board(1, _user(UserRole.SITE_ENGINEER))
    assert eng_board.low_stock_alerts_count == 1
    assert eng_board.boq_overrun_alerts_count == 1
    assert eng_board.stock_items[0].live_stock_qty == 80.0
    assert eng_board.stock_items[0].estimated_budget_amount is None
    assert eng_board.purchase_orders[0].unit_rate is None

    owner_board = service.get_project_inventory_board(1, _user(UserRole.OWNER))
    assert owner_board.stock_items[0].estimated_budget_amount == 158000.0
    assert owner_board.purchase_orders[0].unit_rate == 390.0


def test_inventory_endpoints_require_auth() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/inventory/materials").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: _user(UserRole.SITE_ENGINEER)
        res = client.post(
            "/api/v1/inventory/projects/1/pos",
            json={
                "material_id": 1,
                "vendor_id": 2,
                "ordered_quantity": 10,
                "unit_rate": 100,
            },
        )
        assert res.status_code == 403
    finally:
        app.dependency_overrides.clear()

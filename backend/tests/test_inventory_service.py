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


def test_multi_item_po_lifecycle_grn_fulfillment_and_rate_redaction(
    local_storage: LocalStorageService,
) -> None:
    from pydantic import ValidationError
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.db.base import Base
    from app.db.models.project import Project, ProjectStatus
    from app.db.models.vendor_contractor import VendorContractor
    from app.models.inventory import PurchaseOrderItemCreateRequest
    from app.services.inventory_service import to_po_response

    # Duplicate material_id in items[] fails Pydantic validation
    with pytest.raises(ValidationError):
        PurchaseOrderCreateRequest(
            vendor_id=1,
            items=[
                PurchaseOrderItemCreateRequest(
                    material_id=1, ordered_quantity=10, unit_rate=100
                ),
                PurchaseOrderItemCreateRequest(
                    material_id=1, ordered_quantity=5, unit_rate=120
                ),
            ],
        )

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = SessionLocal()
    try:
        owner = User(
            full_name="Owner Admin",
            phone="9999000001",
            role=UserRole.OWNER.value,
            password_hash="scrypt$00$00",
            assigned_project_ids=[],
            is_active=True,
        )
        eng = User(
            full_name="Site Engineer",
            phone="9999000002",
            role=UserRole.SITE_ENGINEER.value,
            password_hash="scrypt$00$00",
            assigned_project_ids=[],
            is_active=True,
        )
        proj = Project(
            name="SPR Multi PO Greens",
            code="SPR-MP",
            plot_address="Sector 18, Ghaziabad",
            total_plot_area_sqft=15000.0,
            total_floors=3,
            status=ProjectStatus.UNDER_CONSTRUCTION.value,
        )
        mat_cem = Material(
            code="MAT-CEM",
            name="PPC Cement",
            category="Cement",
            unit="bags",
            default_reorder_level=50.0,
            is_active=True,
        )
        mat_stl = Material(
            code="MAT-STL",
            name="TMT Steel 12mm",
            category="Steel",
            unit="MT",
            default_reorder_level=5.0,
            is_active=True,
        )
        mat_aac = Material(
            code="MAT-AAC",
            name="AAC Block",
            category="Masonry",
            unit="pcs",
            default_reorder_level=100.0,
            is_active=True,
        )
        supplier = VendorContractor(
            name="GZB Multi Traders",
            vendor_type=VendorType.MATERIAL_SUPPLIER.value,
            phone="9811000011",
            credit_terms_days=30,
            is_active=True,
        )
        db.add_all([owner, eng, proj, mat_cem, mat_stl, mat_aac, supplier])
        db.commit()
        for obj in (owner, eng, proj, mat_cem, mat_stl, mat_aac, supplier):
            db.refresh(obj)

        service = InventoryService(db)
        storage = local_storage

        po = service.create_purchase_order(
            proj.id,
            PurchaseOrderCreateRequest(
                vendor_id=supplier.id,
                items=[
                    PurchaseOrderItemCreateRequest(
                        material_id=mat_cem.id, ordered_quantity=100.0, unit_rate=390.0
                    ),
                    PurchaseOrderItemCreateRequest(
                        material_id=mat_stl.id, ordered_quantity=5.0, unit_rate=55000.0
                    ),
                ],
                notes="Combined cement & steel order",
            ),
            owner,
        )
        assert len(po.items) == 2
        assert po.ordered_quantity == 105.0
        assert po.status == POStatus.ORDERED.value

        # Site engineer gets redacted unit_rate & total_amount
        eng_resp = to_po_response(po, include_rates=False)
        assert eng_resp.total_amount is None
        assert eng_resp.unit_rate is None
        assert all(i.unit_rate is None and i.line_total is None for i in eng_resp.items)

        owner_resp = to_po_response(po, include_rates=True)
        assert owner_resp.total_amount == 314000.0  # 100*390 + 5*55000

        # Material not in PO is rejected
        with pytest.raises(HTTPException) as bad_mat_exc:
            service.record_grn(
                project_id=proj.id,
                material_id=mat_aac.id,
                received_quantity=50.0,
                challan_number="CH-BAD",
                vehicle_number="UP14AA1111",
                purchase_order_id=po.id,
                notes=None,
                filename="slip.jpg",
                content_type="image/jpeg",
                photo_bytes=b"img",
                user=eng,
                storage=storage,
            )
        assert bad_mat_exc.value.status_code == 400

        # Receiving 100% of Cement ONLY keeps PO partially_received until Steel arrives
        service.record_grn(
            project_id=proj.id,
            material_id=mat_cem.id,
            received_quantity=100.0,
            challan_number="CH-CEM-1",
            vehicle_number="UP14AA2222",
            purchase_order_id=po.id,
            notes=None,
            filename="cem.jpg",
            content_type="image/jpeg",
            photo_bytes=b"img1",
            user=eng,
            storage=storage,
        )
        po_mid = service.pos.get_with_relations(po.id)
        assert po_mid is not None and po_mid.status == POStatus.PARTIALLY_RECEIVED.value

        # Receiving Steel 5 MT completes all line items -> RECEIVED
        service.record_grn(
            project_id=proj.id,
            material_id=mat_stl.id,
            received_quantity=5.0,
            challan_number="CH-STL-1",
            vehicle_number="UP14AA3333",
            purchase_order_id=po.id,
            notes=None,
            filename="stl.jpg",
            content_type="image/jpeg",
            photo_bytes=b"img2",
            user=eng,
            storage=storage,
        )
        po_done = service.pos.get_with_relations(po.id)
        assert po_done is not None and po_done.status == POStatus.RECEIVED.value

        board = service.get_project_inventory_board(proj.id, owner)
        assert board.purchase_orders[0].items[0].received_quantity == 100.0
        assert board.purchase_orders[0].items[1].received_quantity == 5.0
    finally:
        db.close()


def test_material_reference_unit_price_crud_and_site_engineer_redaction() -> None:
    from pydantic import ValidationError
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.db.base import Base
    from app.models.inventory import MaterialCreateRequest, MaterialUpdateRequest

    # Negative reference_unit_price is rejected by Pydantic
    with pytest.raises(ValidationError):
        MaterialCreateRequest(
            code="MAT-NEG",
            name="Bad Material",
            category="Cement",
            unit="bags",
            reference_unit_price=-10.0,
        )

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = SessionLocal()
    try:
        owner = _user(UserRole.OWNER)
        eng = _user(UserRole.SITE_ENGINEER)

        service = InventoryService(db)
        created = service.create_material(
            MaterialCreateRequest(
                code="MAT-REF-1",
                name="Reference Cement",
                category="Cement",
                unit="bags",
                default_reorder_level=50.0,
                reference_unit_price=385.5,
            ),
            owner,
        )
        assert created.reference_unit_price == 385.5

        # Update price and verify explicit None clears it via model_fields_set
        updated = service.update_material(
            created.id,
            MaterialUpdateRequest(reference_unit_price=410.0),
            owner,
        )
        assert updated.reference_unit_price == 410.0

        # HTTP endpoint redacts reference_unit_price for site_engineer, exposes for owner
        app.dependency_overrides[get_db] = lambda: db
        try:
            client = TestClient(app)
            app.dependency_overrides[get_current_user] = lambda: owner
            owner_res = client.get("/api/v1/inventory/materials")
            assert owner_res.status_code == 200
            owner_row = next(
                m for m in owner_res.json() if m["code"] == "MAT-REF-1"
            )
            assert owner_row["reference_unit_price"] == 410.0

            app.dependency_overrides[get_current_user] = lambda: eng
            eng_res = client.get("/api/v1/inventory/materials")
            assert eng_res.status_code == 200
            eng_row = next(
                m for m in eng_res.json() if m["code"] == "MAT-REF-1"
            )
            assert eng_row["reference_unit_price"] is None
        finally:
            app.dependency_overrides.clear()

        cleared = service.update_material(
            created.id,
            MaterialUpdateRequest(reference_unit_price=None),
            owner,
        )
        assert cleared.reference_unit_price is None
    finally:
        db.close()


def test_owner_only_approve_grn_and_raise_bill_atomicity_and_rbac(
    local_storage: LocalStorageService,
) -> None:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.db.base import Base
    from app.db.models.project import Project, ProjectStatus
    from app.db.models.vendor_bill import VendorBill, VendorBillStatus
    from app.db.models.vendor_contractor import VendorContractor
    from app.models.inventory import (
        GRNApproveAndRaiseBillRequest,
        PurchaseOrderItemCreateRequest,
    )

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = SessionLocal()
    try:
        owner = User(
            full_name="Owner Admin",
            phone="9999000001",
            role=UserRole.OWNER.value,
            password_hash="scrypt$00$00",
            assigned_project_ids=[],
            is_active=True,
        )
        accounts = User(
            full_name="Accounts User",
            phone="9999000003",
            role=UserRole.ACCOUNTS_SALES.value,
            password_hash="scrypt$00$00",
            assigned_project_ids=[],
            is_active=True,
        )
        eng = User(
            full_name="Site Engineer",
            phone="9999000002",
            role=UserRole.SITE_ENGINEER.value,
            password_hash="scrypt$00$00",
            assigned_project_ids=[],
            is_active=True,
        )
        proj = Project(
            name="SPR Atomic GRN Towers",
            code="SPR-AG",
            plot_address="Sector 10, Ghaziabad",
            total_plot_area_sqft=12000.0,
            total_floors=4,
            status=ProjectStatus.UNDER_CONSTRUCTION.value,
        )
        mat = Material(
            code="MAT-AG-CEM",
            name="PPC Cement",
            category="Cement",
            unit="bags",
            default_reorder_level=50.0,
            is_active=True,
        )
        supplier = VendorContractor(
            name="GZB Atomic Suppliers",
            vendor_type=VendorType.MATERIAL_SUPPLIER.value,
            phone="9811223344",
            credit_terms_days=30,
            is_active=True,
        )
        db.add_all([owner, accounts, eng, proj, mat, supplier])
        db.commit()
        for obj in (owner, accounts, eng, proj, mat, supplier):
            db.refresh(obj)

        service = InventoryService(db)
        po = service.create_purchase_order(
            proj.id,
            PurchaseOrderCreateRequest(
                vendor_id=supplier.id,
                items=[
                    PurchaseOrderItemCreateRequest(
                        material_id=mat.id, ordered_quantity=100.0, unit_rate=390.0
                    )
                ],
            ),
            owner,
        )
        po_grn = service.record_grn(
            project_id=proj.id,
            material_id=mat.id,
            received_quantity=100.0,
            challan_number="CH-ATOMIC-01",
            vehicle_number="UP14AB1234",
            purchase_order_id=po.id,
            notes=None,
            filename="slip.jpg",
            content_type="image/jpeg",
            photo_bytes=b"img",
            user=eng,
            storage=local_storage,
        )
        non_po_grn = service.record_grn(
            project_id=proj.id,
            material_id=mat.id,
            received_quantity=10.0,
            challan_number="CH-NOPO-01",
            vehicle_number=None,
            purchase_order_id=None,
            notes=None,
            filename="slip2.jpg",
            content_type="image/jpeg",
            photo_bytes=b"img2",
            user=eng,
            storage=local_storage,
        )

        # 1. Site Engineer blocked with 403
        with pytest.raises(HTTPException) as exc:
            service.approve_grn_and_raise_bill(
                po_grn.id,
                GRNApproveAndRaiseBillRequest(
                    vendor_invoice_number="INV-001",
                    bill_date=date.today(),
                    base_amount=39000.0,
                ),
                eng,
            )
        assert exc.value.status_code == 403

        # 1b. Unassigned Project Owner blocked with 403
        unassigned_po_user = User(
            id=999,
            full_name="Other Project Owner",
            phone="9999000099",
            role=UserRole.PROJECT_OWNER.value,
            password_hash="scrypt$00$00",
            assigned_project_ids=[9999],
            is_active=True,
        )
        with pytest.raises(HTTPException) as po_exc:
            service.approve_grn_and_raise_bill(
                po_grn.id,
                GRNApproveAndRaiseBillRequest(
                    vendor_invoice_number="INV-002",
                    bill_date=date.today(),
                    base_amount=39000.0,
                ),
                unassigned_po_user,
            )
        assert po_exc.value.status_code == 403

        # 1c. Accounts & Sales CAN approve GRN & raise bill, but approve_bill_immediately is forced False -> pending_approval
        acct_grn = service.record_grn(
            project_id=proj.id,
            material_id=mat.id,
            received_quantity=20.0,
            challan_number="CH-ACCT-01",
            vehicle_number=None,
            purchase_order_id=po.id,
            notes=None,
            filename="slip3.jpg",
            content_type="image/jpeg",
            photo_bytes=b"img3",
            user=eng,
            storage=local_storage,
        )
        acct_res = service.approve_grn_and_raise_bill(
            acct_grn.id,
            GRNApproveAndRaiseBillRequest(
                vendor_invoice_number="CH-ACCT-01",
                bill_date=date.today(),
                base_amount=7800.0,
                approve_bill_immediately=True,
            ),
            accounts,
        )
        assert acct_res.grn.verification_status == GRNVerificationStatus.VERIFIED
        assert acct_res.bill_status == VendorBillStatus.PENDING_APPROVAL.value
        acct_bill = db.get(VendorBill, acct_res.bill_id)
        assert acct_bill is not None and acct_bill.approved_by_user_id is None

        # 2. Non-PO GRN rejected with 400 and stays pending_verification
        with pytest.raises(HTTPException) as nopo_exc:
            service.approve_grn_and_raise_bill(
                non_po_grn.id,
                GRNApproveAndRaiseBillRequest(
                    vendor_invoice_number="INV-NOPO",
                    bill_date=date.today(),
                    base_amount=3900.0,
                ),
                owner,
            )
        assert nopo_exc.value.status_code == 400
        assert (
            service.grns.get(non_po_grn.id).verification_status
            == GRNVerificationStatus.PENDING_VERIFICATION.value
        )

        # 3. Net payable <= 0 fails cleanly BEFORE mutating GRN (atomicity check)
        with pytest.raises(HTTPException) as bad_net_exc:
            service.approve_grn_and_raise_bill(
                po_grn.id,
                GRNApproveAndRaiseBillRequest(
                    vendor_invoice_number="INV-BADNET",
                    bill_date=date.today(),
                    base_amount=1000.0,
                    tds_deducted=1500.0,
                ),
                owner,
            )
        assert bad_net_exc.value.status_code == 400
        assert (
            service.grns.get(po_grn.id).verification_status
            == GRNVerificationStatus.PENDING_VERIFICATION.value
        )
        assert db.query(VendorBill).count() == 1

        # 4. Owner happy path: verifies GRN + creates immediately Approved 3-way matched bill
        res = service.approve_grn_and_raise_bill(
            po_grn.id,
            GRNApproveAndRaiseBillRequest(
                vendor_invoice_number="CH-ATOMIC-01",
                bill_date=date.today(),
                base_amount=39000.0,
                gst_amount=7020.0,
                tds_deducted=390.0,
                approve_bill_immediately=True,
                notes="Verified and billed in one step",
            ),
            owner,
        )
        assert res.grn.verification_status == GRNVerificationStatus.VERIFIED
        assert res.bill_status == VendorBillStatus.APPROVED.value
        assert res.net_payable == 45630.0
        created_bill = db.get(VendorBill, res.bill_id)
        assert created_bill is not None
        assert created_bill.invoiced_quantity == 100.0
        assert len(created_bill.grn_links) == 1
        assert created_bill.grn_links[0].grn_id == po_grn.id

        # 5. Re-running on already verified GRN is blocked (400)
        with pytest.raises(HTTPException) as dup_exc:
            service.approve_grn_and_raise_bill(
                po_grn.id,
                GRNApproveAndRaiseBillRequest(
                    vendor_invoice_number="CH-ATOMIC-01-DUP",
                    bill_date=date.today(),
                    base_amount=39000.0,
                ),
                owner,
            )
        assert dup_exc.value.status_code == 400
    finally:
        db.close()

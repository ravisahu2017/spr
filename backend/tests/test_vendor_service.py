from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.contractor_payment import ContractorPaymentMode
from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.models.material import Material
from app.db.models.project import Project, ProjectStatus
from app.db.models.purchase_order import POStatus, PurchaseOrder
from app.db.models.purchase_order_item import PurchaseOrderItem
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBill, VendorBillStatus, VendorBillType
from app.db.models.vendor_bill_grn import VendorBillGrn
from app.db.models.vendor_contractor import VendorContractor, VendorType
from app.db.models.vendor_payment import VendorPayment
from app.db.session import get_db
from app.main import app
from app.models.vendor import (
    SupplierCreateRequest,
    VendorBillCreateRequest,
    VendorBillGrnAllocationRequest,
    VendorPaymentCreateRequest,
)
from app.services.vendor_service import VendorService


def _user(role: UserRole = UserRole.OWNER) -> User:
    return User(
        id=1,
        full_name="Test Staff",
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


def _supplier() -> VendorContractor:
    return VendorContractor(
        id=2,
        name="Noida-GZB Steel & Cement Traders",
        vendor_type=VendorType.MATERIAL_SUPPLIER.value,
        phone="9810200102",
        credit_terms_days=30,
        supplied_categories="Cement, Steel",
        city="Ghaziabad",
        is_active=True,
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


def _po() -> PurchaseOrder:
    return PurchaseOrder(
        id=10,
        po_number="PO-SPR-IH-0001",
        project_id=1,
        material_id=1,
        vendor_id=2,
        vendor_name="Noida-GZB Steel & Cement Traders",
        ordered_quantity=800.0,
        unit_rate=390.0,
        status=POStatus.PARTIALLY_RECEIVED.value,
        created_by_user_id=1,
        material=_material(),
        vendor=_supplier(),
        created_at=datetime.now(timezone.utc),
    )


def _grn(
    grn_id: int = 21,
    qty: float = 500.0,
    status_val: GRNVerificationStatus = GRNVerificationStatus.VERIFIED,
) -> GoodsReceiptNote:
    return GoodsReceiptNote(
        id=grn_id,
        grn_number=f"GRN-SPR-IH-{grn_id:04d}",
        project_id=1,
        purchase_order_id=10,
        material_id=1,
        received_quantity=qty,
        challan_number=f"CH-{grn_id}",
        challan_photo_storage_key="k.png",
        challan_photo_filename="k.png",
        challan_photo_content_type="image/png",
        received_by_user_id=2,
        received_at=datetime.now(timezone.utc),
        verification_status=status_val.value,
        material=_material(),
    )


def test_create_supplier_forces_material_supplier_type() -> None:
    mock_db = MagicMock()
    service = VendorService(mock_db)
    service.vendors = MagicMock()
    service.vendors.get_by_name.return_value = None
    service.vendors.create.side_effect = lambda v: setattr(v, "id", 7) or v

    created = service.create_supplier(
        SupplierCreateRequest(
            name="Vaishali Aggregates",
            phone="9811223344",
            credit_terms_days=21,
            supplied_categories="Aggregates, Sand",
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert created.vendor_type == VendorType.MATERIAL_SUPPLIER.value
    assert created.credit_terms_days == 21


def test_create_vendor_bill_enforces_three_way_match() -> None:
    mock_db = MagicMock()
    service = VendorService(mock_db)
    service.projects = MagicMock()
    service.pos = MagicMock()
    service.grns = MagicMock()
    service.bills = MagicMock()

    service.projects.get.return_value = _project()
    service.pos.get_with_relations.return_value = _po()
    service.bills.count_for_project.return_value = 0

    # 1. Reject invoice with no GRNs
    with pytest.raises(HTTPException) as exc_no_grn:
        service.create_bill(
            1,
            VendorBillCreateRequest(
                purchase_order_id=10,
                bill_type=VendorBillType.INVOICE,
                vendor_invoice_number="INV-001",
                bill_date=date.today(),
                base_amount=100000.0,
                grn_allocations=[],
            ),
            _user(UserRole.ACCOUNTS_SALES),
        )
    assert exc_no_grn.value.status_code == 400

    # 2. Reject pending_verification or flagged GRN
    for bad_status in (
        GRNVerificationStatus.PENDING_VERIFICATION,
        GRNVerificationStatus.FLAGGED,
    ):
        service.grns.get.return_value = _grn(grn_id=21, qty=500.0, status_val=bad_status)
        with pytest.raises(HTTPException) as exc_bad_status:
            service.create_bill(
                1,
                VendorBillCreateRequest(
                    purchase_order_id=10,
                    vendor_invoice_number="INV-001",
                    bill_date=date.today(),
                    base_amount=100000.0,
                    grn_allocations=[
                        VendorBillGrnAllocationRequest(grn_id=21, billed_quantity=100.0)
                    ],
                ),
                _user(UserRole.ACCOUNTS_SALES),
            )
        assert exc_bad_status.value.status_code == 400
        assert "3-way match blocked" in exc_bad_status.value.detail

    # 3. Reject invoiced qty exceeding remaining verified GRN balance
    service.grns.get.return_value = _grn(
        grn_id=21, qty=500.0, status_val=GRNVerificationStatus.VERIFIED
    )
    service.bills.sum_billed_qty_for_grn.return_value = 350.0
    with pytest.raises(HTTPException) as exc_over_qty:
        service.create_bill(
            1,
            VendorBillCreateRequest(
                purchase_order_id=10,
                vendor_invoice_number="INV-002",
                bill_date=date.today(),
                base_amount=80000.0,
                grn_allocations=[
                    VendorBillGrnAllocationRequest(grn_id=21, billed_quantity=200.0)
                ],
            ),
            _user(UserRole.ACCOUNTS_SALES),
        )
    assert exc_over_qty.value.status_code == 400

    # 4. Valid 3-way matched bill computes net_payable & due_date from credit terms
    bill_day = date(2026, 12, 1)
    service.bills.sum_billed_qty_for_grn.return_value = 350.0
    service.bills.create.side_effect = lambda b: setattr(b, "id", 55) or b
    service.bills.get_with_relations.return_value = None

    created = service.create_bill(
        1,
        VendorBillCreateRequest(
            purchase_order_id=10,
            vendor_invoice_number="TAX-INV-902",
            bill_date=bill_day,
            base_amount=58500.0,
            gst_amount=10530.0,
            tds_deducted=585.0,
            debit_note_amount=445.0,
            advance_adjusted=5000.0,
            grn_allocations=[
                VendorBillGrnAllocationRequest(grn_id=21, billed_quantity=150.0)
            ],
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert created.bill_number == "VBILL-SPR-IH-0001"
    assert created.invoiced_quantity == 150.0
    assert created.due_date == bill_day + timedelta(days=30)
    assert created.net_payable == 63000.0
    service.bills.create_grn_links.assert_called_once()


def test_approve_vendor_bill_requires_owner_and_rechecks_grn() -> None:
    mock_db = MagicMock()
    service = VendorService(mock_db)
    service.bills = MagicMock()

    with pytest.raises(HTTPException) as exc_role:
        service.approve_bill(1, _user(UserRole.ACCOUNTS_SALES))
    assert exc_role.value.status_code == 403

    flagged_grn = _grn(grn_id=21, qty=500.0, status_val=GRNVerificationStatus.FLAGGED)
    bill = VendorBill(
        id=1,
        bill_number="VBILL-SPR-IH-0001",
        project_id=1,
        vendor_id=2,
        purchase_order_id=10,
        bill_type=VendorBillType.INVOICE.value,
        vendor_invoice_number="INV-902",
        bill_date=date.today(),
        due_date=date.today() + timedelta(days=30),
        invoiced_quantity=150.0,
        base_amount=50000.0,
        gst_amount=9000.0,
        tds_deducted=0.0,
        debit_note_amount=0.0,
        advance_adjusted=0.0,
        net_payable=59000.0,
        status=VendorBillStatus.PENDING_APPROVAL.value,
        created_by_user_id=1,
        grn_links=[VendorBillGrn(id=1, vendor_bill_id=1, grn_id=21, billed_quantity=150.0, grn=flagged_grn)],
    )
    service.bills.get_with_relations.return_value = bill

    with pytest.raises(HTTPException) as exc_recheck:
        service.approve_bill(1, _user(UserRole.OWNER))
    assert exc_recheck.value.status_code == 400
    assert "Approval blocked" in exc_recheck.value.detail

    flagged_grn.verification_status = GRNVerificationStatus.VERIFIED.value
    service.approve_bill(1, _user(UserRole.OWNER))
    assert service.bills.update.call_args[0][1]["status"] == VendorBillStatus.APPROVED.value


def test_record_vendor_payment_prevents_overpayment_and_computes_ledger() -> None:
    mock_db = MagicMock()
    service = VendorService(mock_db)
    service.projects = MagicMock()
    service.vendors = MagicMock()
    service.pos = MagicMock()
    service.grns = MagicMock()
    service.bills = MagicMock()
    service.payments = MagicMock()

    service.projects.get.return_value = _project()
    approved_bill = VendorBill(
        id=5,
        bill_number="VBILL-SPR-IH-0002",
        project_id=1,
        vendor_id=2,
        purchase_order_id=10,
        bill_type=VendorBillType.INVOICE.value,
        vendor_invoice_number="INV-999",
        bill_date=date.today() - timedelta(days=40),
        due_date=date.today() - timedelta(days=10),
        invoiced_quantity=500.0,
        base_amount=195000.0,
        gst_amount=0.0,
        tds_deducted=0.0,
        debit_note_amount=0.0,
        advance_adjusted=0.0,
        net_payable=195000.0,
        status=VendorBillStatus.APPROVED.value,
        created_by_user_id=1,
        vendor=_supplier(),
        purchase_order=_po(),
        grn_links=[],
        payments=[],
    )
    service.bills.get_with_relations.return_value = approved_bill
    service.payments.sum_for_bill.return_value = 100000.0
    service.payments.count_for_project.return_value = 1
    service.payments.create.side_effect = lambda p: p

    with pytest.raises(HTTPException) as exc_over:
        service.record_payment(
            1,
            VendorPaymentCreateRequest(
                bill_id=5,
                payment_date=date.today(),
                amount_paid=96000.0,
                payment_mode=ContractorPaymentMode.NEFT_RTGS,
            ),
            _user(UserRole.ACCOUNTS_SALES),
        )
    assert exc_over.value.status_code == 400

    pay = service.record_payment(
        1,
        VendorPaymentCreateRequest(
            bill_id=5,
            payment_date=date.today(),
            amount_paid=95000.0,
            payment_mode=ContractorPaymentMode.NEFT_RTGS,
            reference_number="UTR-5510",
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert pay.payment_number == "VPAY-SPR-IH-0002"
    service.bills.update.assert_called_with(
        approved_bill, {"status": VendorBillStatus.PAID.value}
    )

    # Ledger overdue calculation
    approved_bill.status = VendorBillStatus.PARTIALLY_PAID.value
    part_pay = VendorPayment(
        id=1,
        payment_number="VPAY-SPR-IH-0001",
        project_id=1,
        vendor_id=2,
        bill_id=5,
        payment_date=date.today() - timedelta(days=5),
        amount_paid=100000.0,
        payment_mode=ContractorPaymentMode.NEFT_RTGS.value,
        recorded_by_user_id=1,
        vendor=_supplier(),
        bill=approved_bill,
    )
    approved_bill.payments = [part_pay]
    service.vendors.list_vendors.return_value = [_supplier()]
    service.pos.list_for_project.return_value = [_po()]
    service.grns.list_for_project.return_value = [_grn()]
    service.bills.list_for_project.return_value = [approved_bill]
    service.bills.sum_billed_qty_by_grn.return_value = {21: 500.0}
    service.payments.list_for_project.return_value = [part_pay]

    board = service.get_project_vendor_board(1, _user(UserRole.OWNER))
    assert board.total_po_value == 312000.0  # 800 * 390
    assert board.total_verified_grn_value == 195000.0  # 500 * 390
    assert board.total_outstanding_payable == 95000.0
    assert board.overdue_bills_count == 1
    assert board.vendor_ledger[0].overdue_amount == 95000.0

    # Non-material_supplier legacy POs should not inflate PO KPI totals vs ledger sum
    legacy_contractor = VendorContractor(
        id=9,
        name="Legacy Civil Contractor",
        vendor_type=VendorType.CIVIL_CONTRACTOR.value,
        phone="9810000009",
        credit_terms_days=30,
        is_active=True,
    )
    non_supplier_po = PurchaseOrder(
        id=11,
        po_number="PO-SPR-IH-0003",
        project_id=1,
        material_id=1,
        vendor_id=9,
        vendor_name="Legacy Civil Contractor",
        ordered_quantity=100.0,
        unit_rate=500.0,
        status=POStatus.PARTIALLY_RECEIVED.value,
        created_by_user_id=1,
        material=_material(),
        vendor=legacy_contractor,
        created_at=datetime.now(timezone.utc),
    )
    service.pos.list_for_project.return_value = [_po(), non_supplier_po]
    board_filtered = service.get_project_vendor_board(1, _user(UserRole.OWNER))
    assert board_filtered.active_pos_count == 1
    assert board_filtered.total_po_value == 312000.0
    assert board_filtered.total_po_value == round(
        sum(r.total_po_value for r in board_filtered.vendor_ledger), 2
    )


def test_vendor_endpoints_block_site_engineer() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/vendors").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: _user(UserRole.SITE_ENGINEER)
        assert client.get("/api/v1/vendors").status_code == 403
        assert client.get("/api/v1/vendors/projects/1").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_multi_item_po_vendor_board_computes_per_material_rates_and_totals() -> None:
    mock_db = MagicMock()
    service = VendorService(mock_db)
    service.projects = MagicMock()
    service.vendors = MagicMock()
    service.pos = MagicMock()
    service.grns = MagicMock()
    service.bills = MagicMock()
    service.payments = MagicMock()

    service.projects.get.return_value = _project()
    supplier = _supplier()
    mat_cem = _material()
    mat_stl = Material(
        id=2,
        code="MAT-TMT-12",
        name="TMT Steel 12mm",
        category="Steel",
        unit="MT",
        default_reorder_level=5.0,
        is_active=True,
    )
    multi_po = PurchaseOrder(
        id=30,
        po_number="PO-SPR-IH-0030",
        project_id=1,
        material_id=mat_cem.id,
        vendor_id=supplier.id,
        vendor_name=supplier.name,
        ordered_quantity=105.0,
        unit_rate=390.0,
        status=POStatus.PARTIALLY_RECEIVED.value,
        created_by_user_id=1,
        material=mat_cem,
        vendor=supplier,
        created_at=datetime.now(timezone.utc),
    )
    multi_po.items = [
        PurchaseOrderItem(
            id=101,
            purchase_order_id=30,
            material_id=mat_cem.id,
            ordered_quantity=100.0,
            unit_rate=390.0,
            material=mat_cem,
        ),
        PurchaseOrderItem(
            id=102,
            purchase_order_id=30,
            material_id=mat_stl.id,
            ordered_quantity=5.0,
            unit_rate=55000.0,
            material=mat_stl,
        ),
    ]
    grn_cem = GoodsReceiptNote(
        id=31,
        grn_number="GRN-SPR-IH-0031",
        project_id=1,
        purchase_order_id=30,
        material_id=mat_cem.id,
        received_quantity=50.0,
        challan_number="CH-31",
        challan_photo_storage_key="k1",
        challan_photo_filename="c1.jpg",
        challan_photo_content_type="image/jpeg",
        received_by_user_id=3,
        received_at=datetime.now(timezone.utc),
        verification_status=GRNVerificationStatus.VERIFIED.value,
        material=mat_cem,
        purchase_order=multi_po,
    )
    grn_stl = GoodsReceiptNote(
        id=32,
        grn_number="GRN-SPR-IH-0032",
        project_id=1,
        purchase_order_id=30,
        material_id=mat_stl.id,
        received_quantity=2.0,
        challan_number="CH-32",
        challan_photo_storage_key="k2",
        challan_photo_filename="c2.jpg",
        challan_photo_content_type="image/jpeg",
        received_by_user_id=3,
        received_at=datetime.now(timezone.utc),
        verification_status=GRNVerificationStatus.VERIFIED.value,
        material=mat_stl,
        purchase_order=multi_po,
    )

    service.vendors.list_vendors.return_value = [supplier]
    service.pos.list_for_project.return_value = [multi_po]
    service.grns.list_for_project.return_value = [grn_cem, grn_stl]
    service.grns.sum_by_po_and_material.return_value = {30: {1: 50.0, 2: 2.0}}
    service.bills.list_for_project.return_value = []
    service.bills.sum_billed_qty_by_grn.return_value = {}
    service.payments.list_for_project.return_value = []

    board = service.get_project_vendor_board(1, _user(UserRole.OWNER))
    # 100*390 + 5*55000 = 39000 + 275000 = 314000
    assert board.total_po_value == 314000.0
    # 50*390 + 2*55000 = 19500 + 110000 = 129500
    assert board.total_verified_grn_value == 129500.0
    rates_by_grn = {g.grn_id: g.po_unit_rate for g in board.eligible_grns}
    assert rates_by_grn[31] == 390.0
    assert rates_by_grn[32] == 55000.0
    assert board.purchase_orders[0].total_amount == 314000.0
    assert len(board.purchase_orders[0].items) == 2

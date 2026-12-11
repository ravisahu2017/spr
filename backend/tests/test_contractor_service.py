from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.construction_stage import StageScope
from app.db.models.contractor_bill import (
    ContractorBill,
    ContractorBillStatus,
    ContractorBillType,
)
from app.db.models.contractor_payment import ContractorPayment, ContractorPaymentMode
from app.db.models.contractor_work_order import ContractorWorkOrder, WorkOrderStatus
from app.db.models.project import Project, ProjectStatus
from app.db.models.project_milestone import MilestoneStatus, ProjectMilestone
from app.db.models.user import User, UserRole
from app.db.models.vendor_contractor import VendorContractor, VendorType
from app.db.session import get_db
from app.main import app
from app.models.contractor import (
    ContractorBillCreateRequest,
    ContractorPaymentCreateRequest,
    ContractorWorkOrderCreateRequest,
    VendorContractorCreateRequest,
)
from app.services.contractor_service import ContractorService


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


def _vendor() -> VendorContractor:
    return VendorContractor(
        id=1,
        name="Shree Balaji Civil Works",
        vendor_type=VendorType.CIVIL_CONTRACTOR.value,
        phone="9810200101",
        city="Ghaziabad",
        is_active=True,
    )


def _work_order() -> ContractorWorkOrder:
    return ContractorWorkOrder(
        id=10,
        work_order_number="WO-SPR-IH-0001",
        project_id=1,
        vendor_id=1,
        scope_description="RCC Superstructure",
        contract_amount=2400000.0,
        retention_percentage=5.0,
        status=WorkOrderStatus.ACTIVE.value,
        vendor=_vendor(),
        created_at=datetime.now(timezone.utc),
    )


def _milestone(pct: int = 100, verified: bool = True) -> ProjectMilestone:
    return ProjectMilestone(
        id=20,
        project_id=1,
        floor_id=3,
        stage_id=5,
        stage_name="Slab Casting",
        scope=StageScope.FLOOR.value,
        sequence_order=205,
        completion_percentage=pct,
        status=MilestoneStatus.COMPLETED.value if pct >= 100 else MilestoneStatus.IN_PROGRESS.value,
        is_verified=verified,
        floor=BuildingFloor(
            id=3,
            project_id=1,
            name="1st Floor",
            floor_type=FloorType.RESIDENTIAL_FLOOR.value,
            floor_number=1,
            sort_order=2,
            total_units_planned=4,
        ),
    )


def test_create_bill_calculates_retention_and_net_payable() -> None:
    mock_db = MagicMock()
    service = ContractorService(mock_db)
    service.projects = MagicMock()
    service.work_orders = MagicMock()
    service.milestones = MagicMock()
    service.bills = MagicMock()

    service.projects.get.return_value = _project()
    service.work_orders.get.return_value = _work_order()
    service.milestones.get.return_value = _milestone(pct=100, verified=True)
    service.bills.count_for_project.return_value = 0
    service.bills.create.side_effect = lambda b: setattr(b, "id", 99) or b
    service.bills.get_with_relations.return_value = None

    bill = service.create_bill(
        1,
        ContractorBillCreateRequest(
            work_order_id=10,
            linked_milestone_id=20,
            bill_type=ContractorBillType.MILESTONE_TRANCHE,
            bill_date=date.today(),
            gross_amount=400000.0,
            advance_adjusted=50000.0,
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert bill.bill_number == "BILL-SPR-IH-0001"
    assert bill.retention_held == 20000.0  # 5% of 400,000
    assert bill.net_payable == 330000.0  # 400k - 20k retention - 50k advance


def test_approve_bill_enforces_milestone_gate_and_owner_role() -> None:
    mock_db = MagicMock()
    service = ContractorService(mock_db)
    service.bills = MagicMock()

    with pytest.raises(HTTPException) as exc_sales:
        service.approve_bill(1, _user(UserRole.ACCOUNTS_SALES))
    assert exc_sales.value.status_code == 403

    unverified_bill = ContractorBill(
        id=1,
        bill_number="BILL-SPR-IH-0001",
        project_id=1,
        work_order_id=10,
        vendor_id=1,
        linked_milestone_id=20,
        bill_type=ContractorBillType.MILESTONE_TRANCHE.value,
        bill_date=date.today(),
        gross_amount=200000.0,
        retention_held=10000.0,
        advance_adjusted=0.0,
        net_payable=190000.0,
        status=ContractorBillStatus.PENDING_APPROVAL.value,
        linked_milestone=_milestone(pct=100, verified=False),
    )
    service.bills.get_with_relations.return_value = unverified_bill

    with pytest.raises(HTTPException) as exc_gate:
        service.approve_bill(1, _user(UserRole.OWNER))
    assert exc_gate.value.status_code == 400
    assert "Milestone tranche gated" in exc_gate.value.detail

    unverified_bill.linked_milestone = _milestone(pct=100, verified=True)
    service.approve_bill(1, _user(UserRole.OWNER))
    assert service.bills.update.call_args[0][1]["status"] == ContractorBillStatus.APPROVED.value


def test_record_payment_prevents_overpayment_and_marks_bill_paid() -> None:
    mock_db = MagicMock()
    service = ContractorService(mock_db)
    service.projects = MagicMock()
    service.bills = MagicMock()
    service.payments = MagicMock()

    service.projects.get.return_value = _project()
    approved_bill = ContractorBill(
        id=5,
        bill_number="BILL-SPR-IH-0002",
        project_id=1,
        work_order_id=10,
        vendor_id=1,
        linked_milestone_id=20,
        bill_type=ContractorBillType.MILESTONE_TRANCHE.value,
        bill_date=date.today(),
        gross_amount=100000.0,
        retention_held=5000.0,
        advance_adjusted=0.0,
        net_payable=95000.0,
        status=ContractorBillStatus.APPROVED.value,
        linked_milestone=_milestone(pct=100, verified=True),
    )
    service.bills.get_with_relations.return_value = approved_bill
    service.payments.sum_for_bill.return_value = 50000.0
    service.payments.count_for_project.return_value = 1
    service.payments.create.side_effect = lambda p: p

    with pytest.raises(HTTPException) as exc_over:
        service.record_payment(
            1,
            ContractorPaymentCreateRequest(
                bill_id=5,
                payment_date=date.today(),
                amount_paid=60000.0,
                payment_mode=ContractorPaymentMode.NEFT_RTGS,
            ),
            _user(UserRole.ACCOUNTS_SALES),
        )
    assert exc_over.value.status_code == 400

    pay = service.record_payment(
        1,
        ContractorPaymentCreateRequest(
            bill_id=5,
            payment_date=date.today(),
            amount_paid=45000.0,
            payment_mode=ContractorPaymentMode.NEFT_RTGS,
            reference_number="UTR-1234",
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert pay.payment_number == "PAY-SPR-IH-0002"
    service.bills.update.assert_called_with(
        approved_bill, {"status": ContractorBillStatus.PAID.value}
    )


def test_contractor_ledger_computes_retention_advances_and_blocks_site_engineer() -> None:
    mock_db = MagicMock()
    service = ContractorService(mock_db)
    service.projects = MagicMock()
    service.vendors = MagicMock()
    service.work_orders = MagicMock()
    service.bills = MagicMock()
    service.payments = MagicMock()

    with pytest.raises(HTTPException) as exc_eng:
        service.get_project_contractor_board(1, _user(UserRole.SITE_ENGINEER))
    assert exc_eng.value.status_code == 403

    v = _vendor()
    wo = _work_order()
    now = datetime.now(timezone.utc)
    pay1 = ContractorPayment(
        id=1,
        payment_number="PAY-SPR-IH-0001",
        project_id=1,
        vendor_id=1,
        bill_id=1,
        payment_date=date.today(),
        amount_paid=200000.0,
        payment_mode=ContractorPaymentMode.NEFT_RTGS.value,
        recorded_by_user_id=1,
        vendor=v,
    )
    bill1 = ContractorBill(
        id=1,
        bill_number="BILL-SPR-IH-0001",
        project_id=1,
        work_order_id=10,
        vendor_id=1,
        bill_type=ContractorBillType.ADVANCE.value,
        bill_date=date.today(),
        gross_amount=200000.0,
        retention_held=0.0,
        advance_adjusted=0.0,
        net_payable=200000.0,
        status=ContractorBillStatus.PAID.value,
        vendor=v,
        work_order=wo,
        payments=[pay1],
    )
    bill2 = ContractorBill(
        id=2,
        bill_number="BILL-SPR-IH-0002",
        project_id=1,
        work_order_id=10,
        vendor_id=1,
        linked_milestone_id=20,
        bill_type=ContractorBillType.MILESTONE_TRANCHE.value,
        bill_date=date.today(),
        gross_amount=400000.0,
        retention_held=20000.0,
        advance_adjusted=50000.0,
        net_payable=330000.0,
        status=ContractorBillStatus.APPROVED.value,
        vendor=v,
        work_order=wo,
        linked_milestone=_milestone(100, True),
        payments=[],
    )
    pay1.bill = bill1
    wo.created_at = now

    service.projects.get.return_value = _project()
    service.vendors.list_vendors.return_value = [v]
    service.work_orders.list_for_project.return_value = [wo]
    service.bills.list_for_project.return_value = [bill1, bill2]
    service.payments.list_for_project.return_value = [pay1]

    board = service.get_project_contractor_board(1, _user(UserRole.OWNER))
    assert board.total_paid_amount == 200000.0
    assert board.total_retention_held == 20000.0
    assert board.total_net_payable == 330000.0
    assert board.vendor_ledger[0].advances_paid == 200000.0


def test_contractor_endpoints_rbac() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/contractors/vendors").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: _user(UserRole.SITE_ENGINEER)
        assert client.get("/api/v1/contractors/vendors").status_code == 403
        assert client.get("/api/v1/contractors/projects/1").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_contractor_service_excludes_material_suppliers() -> None:
    mock_db = MagicMock()
    service = ContractorService(mock_db)
    service.vendors = MagicMock()
    service.projects = MagicMock()
    service.work_orders = MagicMock()
    service.bills = MagicMock()
    service.payments = MagicMock()

    contractor = _vendor()
    supplier = VendorContractor(
        id=2,
        name="Noida-GZB Steel & Cement Traders",
        vendor_type=VendorType.MATERIAL_SUPPLIER.value,
        phone="9810200102",
        city="Ghaziabad",
        is_active=True,
    )
    service.vendors.list_vendors.return_value = [contractor, supplier]

    listed = service.list_vendors(_user(UserRole.OWNER))
    assert [v.id for v in listed] == [1]

    with pytest.raises(HTTPException) as exc_create:
        service.create_vendor(
            VendorContractorCreateRequest(
                name="Supplier X",
                vendor_type=VendorType.MATERIAL_SUPPLIER,
                phone="9810200199",
            ),
            _user(UserRole.OWNER),
        )
    assert exc_create.value.status_code == 400

    service.projects.get.return_value = _project()
    service.vendors.get.return_value = supplier
    with pytest.raises(HTTPException) as exc_wo:
        service.create_work_order(
            1,
            ContractorWorkOrderCreateRequest(
                vendor_id=2,
                scope_description="Supply steel",
                contract_amount=100000.0,
            ),
            _user(UserRole.OWNER),
        )
    assert exc_wo.value.status_code == 400

    supplier_wo = ContractorWorkOrder(
        id=11,
        work_order_number="WO-SUP",
        project_id=1,
        vendor_id=2,
        scope_description="Legacy",
        contract_amount=50000.0,
        retention_percentage=0.0,
        status=WorkOrderStatus.ACTIVE.value,
        vendor=supplier,
        created_at=datetime.now(timezone.utc),
    )
    service.work_orders.list_for_project.return_value = [_work_order(), supplier_wo]
    service.bills.list_for_project.return_value = []
    service.payments.list_for_project.return_value = []

    board = service.get_project_contractor_board(1, _user(UserRole.OWNER))
    assert [wo.vendor_id for wo in board.work_orders] == [1]


from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.boq_budget import BOQBudget
from app.db.models.construction_stage import StageScope
from app.db.models.contractor_bill import ContractorBillStatus, ContractorBillType
from app.db.models.contractor_work_order import WorkOrderStatus
from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.models.project import Project, ProjectStatus
from app.db.models.project_milestone import MilestoneStatus, ProjectMilestone
from app.db.models.purchase_order import POStatus, PurchaseOrder
from app.db.models.site_photo import SitePhoto
from app.db.models.site_progress_log import SiteProgressLog
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBillStatus, VendorBillType
from app.db.models.vendor_contractor import VendorType
from app.db.session import get_db
from app.main import app
from app.models.contractor import (
    ContractorBillResponse,
    ContractorWorkOrderResponse,
    ProjectContractorBoardResponse,
)
from app.models.inventory import LiveStockItemResponse, ProjectInventoryBoardResponse
from app.models.vendor import ProjectVendorBoardResponse, VendorBillResponse
from app.services.dashboard_service import DashboardService


def _user(role: UserRole) -> User:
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


def test_owner_dashboard_blocks_non_owner_roles() -> None:
    mock_db = MagicMock()
    service = DashboardService(mock_db)

    for role in (UserRole.SITE_ENGINEER, UserRole.ACCOUNTS_SALES):
        with pytest.raises(HTTPException) as exc:
            service.get_owner_dashboard(_user(role))
        assert exc.value.status_code == 403


def test_owner_dashboard_aggregates_progress_spend_stock_bills_and_photos() -> None:
    mock_db = MagicMock()
    service = DashboardService(mock_db)
    service.projects = MagicMock()
    service.milestones = MagicMock()
    service.photos = MagicMock()
    service.inventory = MagicMock()
    service.contractors = MagicMock()
    service.vendors = MagicMock()

    now = datetime.now(timezone.utc)
    proj = Project(
        id=1,
        name="SPR Imperial Heights",
        code="SPR-IH",
        plot_address="Indirapuram, Ghaziabad",
        total_plot_area_sqft=18500.0,
        total_floors=5,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
    )
    proj.floors = [MagicMock(), MagicMock()]
    service.projects.list_projects.return_value = [proj]

    service.milestones.list_for_project.return_value = [
        ProjectMilestone(
            id=1,
            project_id=1,
            stage_id=1,
            stage_name="Excavation",
            scope=StageScope.PROJECT.value,
            sequence_order=1,
            completion_percentage=100,
            status=MilestoneStatus.COMPLETED.value,
        ),
        ProjectMilestone(
            id=2,
            project_id=1,
            stage_id=2,
            stage_name="Foundation",
            scope=StageScope.PROJECT.value,
            sequence_order=2,
            completion_percentage=50,
            status=MilestoneStatus.IN_PROGRESS.value,
        ),
    ]

    service.inventory.get_project_inventory_board.return_value = (
        ProjectInventoryBoardResponse(
            project_id=1,
            project_name="SPR Imperial Heights",
            project_code="SPR-IH",
            total_materials_tracked=1,
            low_stock_alerts_count=1,
            boq_overrun_alerts_count=0,
            pending_grns_count=1,
            stock_items=[
                LiveStockItemResponse(
                    material_id=1,
                    material_code="MAT-CEM-PPC",
                    material_name="Cement (PPC 50kg Bag)",
                    category="Cement",
                    unit="bags",
                    boq_estimated_qty=1000,
                    estimated_budget_amount=400000,
                    total_ordered_qty=500,
                    total_grn_qty=300,
                    total_consumed_qty=200,
                    live_stock_qty=100,
                    low_stock_threshold=150,
                    is_low_stock=True,
                    is_boq_overrun=False,
                    boq_variance_qty=800,
                )
            ],
        )
    )
    service.inventory.boqs.list_for_project.return_value = [
        BOQBudget(
            id=1,
            project_id=1,
            material_id=1,
            estimated_quantity=1000,
            estimated_unit_rate=400,
            low_stock_threshold=150,
        )
    ]
    service.inventory.pos.list_for_project.return_value = [
        PurchaseOrder(
            id=10,
            po_number="PO-1",
            project_id=1,
            material_id=1,
            vendor_name="Supplier",
            ordered_quantity=500,
            unit_rate=390,
            status=POStatus.PARTIALLY_RECEIVED.value,
            created_by_user_id=1,
        )
    ]
    service.inventory.grns.list_for_project.return_value = [
        GoodsReceiptNote(
            id=11,
            grn_number="GRN-1",
            project_id=1,
            purchase_order_id=10,
            material_id=1,
            received_quantity=300,
            challan_number="CH-1",
            challan_photo_storage_key="k.png",
            challan_photo_filename="k.png",
            challan_photo_content_type="image/png",
            received_by_user_id=1,
            received_at=now,
            verification_status=GRNVerificationStatus.VERIFIED.value,
        )
    ]

    service.contractors.get_project_contractor_board.return_value = (
        ProjectContractorBoardResponse(
            project_id=1,
            project_name="SPR Imperial Heights",
            project_code="SPR-IH",
            active_work_orders_count=1,
            total_paid_amount=200000.0,
            total_retention_held=10000.0,
            total_net_payable=150000.0,
            pending_bills_count=1,
            work_orders=[
                ContractorWorkOrderResponse(
                    id=1,
                    work_order_number="WO-1",
                    project_id=1,
                    vendor_id=1,
                    vendor_name="Shree Balaji",
                    vendor_type=VendorType.CIVIL_CONTRACTOR,
                    scope_description="RCC",
                    contract_amount=1000000.0,
                    retention_percentage=5.0,
                    status=WorkOrderStatus.ACTIVE,
                    created_at=now,
                )
            ],
            bills=[
                ContractorBillResponse(
                    id=5,
                    bill_number="BILL-1",
                    project_id=1,
                    work_order_id=1,
                    work_order_number="WO-1",
                    vendor_id=1,
                    vendor_name="Shree Balaji",
                    milestone_label="1st Floor · Slab Casting",
                    milestone_gate_passed=False,
                    bill_type=ContractorBillType.MILESTONE_TRANCHE,
                    bill_date=date.today(),
                    gross_amount=150000.0,
                    retention_held=7500.0,
                    advance_adjusted=0.0,
                    net_payable=142500.0,
                    amount_paid=0.0,
                    balance_remaining=142500.0,
                    status=ContractorBillStatus.PENDING_APPROVAL,
                )
            ],
        )
    )
    service.vendors.get_project_vendor_board.return_value = ProjectVendorBoardResponse(
        project_id=1,
        project_name="SPR Imperial Heights",
        project_code="SPR-IH",
        active_pos_count=1,
        total_po_value=195000.0,
        total_verified_grn_value=117000.0,
        total_invoiced_amount=117000.0,
        total_paid_amount=50000.0,
        total_outstanding_payable=117000.0,
        pending_bills_count=1,
        overdue_bills_count=0,
        bills=[
            VendorBillResponse(
                id=12,
                bill_number="VBILL-1",
                project_id=1,
                vendor_id=2,
                vendor_name="Noida-GZB Traders",
                purchase_order_id=10,
                po_number="PO-1",
                material_name="Cement (PPC 50kg Bag)",
                material_unit="bags",
                bill_type=VendorBillType.INVOICE,
                vendor_invoice_number="INV-10",
                bill_date=date.today(),
                due_date=date.today(),
                invoiced_quantity=300.0,
                base_amount=117000.0,
                gst_amount=0.0,
                tds_deducted=0.0,
                debit_note_amount=0.0,
                advance_adjusted=0.0,
                net_payable=117000.0,
                amount_paid=0.0,
                balance_remaining=117000.0,
                status=VendorBillStatus.PENDING_APPROVAL,
                is_overdue=False,
                days_overdue=0,
                created_at=now,
            ),
            VendorBillResponse(
                id=13,
                bill_number="VBILL-ADV-1",
                project_id=1,
                vendor_id=2,
                vendor_name="Noida-GZB Traders",
                purchase_order_id=10,
                po_number="PO-1",
                material_name="Cement (PPC 50kg Bag)",
                material_unit="bags",
                bill_type=VendorBillType.ADVANCE,
                vendor_invoice_number="ADV-1",
                bill_date=date.today(),
                due_date=date.today(),
                invoiced_quantity=0.0,
                base_amount=50000.0,
                gst_amount=0.0,
                tds_deducted=0.0,
                debit_note_amount=0.0,
                advance_adjusted=0.0,
                net_payable=50000.0,
                amount_paid=50000.0,
                balance_remaining=0.0,
                status=VendorBillStatus.PAID,
                is_overdue=False,
                days_overdue=0,
                created_at=now,
            ),
        ],
    )

    owner = _user(UserRole.OWNER)
    log = SiteProgressLog(
        id=9,
        project_id=1,
        milestone_id=2,
        logged_by_user_id=2,
        log_date=date.today(),
        completion_percentage=50,
        logged_by=owner,
        milestone=ProjectMilestone(
            id=2,
            project_id=1,
            stage_id=2,
            stage_name="Foundation",
            scope=StageScope.PROJECT.value,
            sequence_order=2,
        ),
    )
    service.photos.list_recent_all.return_value = [
        SitePhoto(
            id=88,
            progress_log_id=9,
            project_id=1,
            milestone_id=2,
            uploaded_by_user_id=2,
            storage_key="p.jpg",
            original_filename="p.jpg",
            content_type="image/jpeg",
            caption="Footing concrete",
            captured_at=now,
            progress_log=log,
        )
    ]

    result = service.get_owner_dashboard(owner)
    assert result.total_projects == 1
    assert result.average_completion_percentage == 75
    assert result.total_estimated_budget == 1400000.0  # 400k BOQ + 1000k WO
    assert result.total_material_spend == 167000.0  # 117k GRN + 50k unadjusted advance
    assert result.total_contractor_paid == 200000.0
    assert result.total_vendor_paid == 50000.0
    assert result.total_expenditure_to_date == 367000.0
    assert result.total_low_stock_alerts == 1
    assert result.total_pending_bills_count == 2  # 1 contractor + 1 vendor bill
    assert result.total_pending_bills_amount == 259500.0  # 142.5k + 117k
    assert {b.bill_category for b in result.pending_bills} == {"contractor", "vendor"}
    assert result.recent_photos[0].photo_id == 88


def test_owner_dashboard_endpoint_rbac() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/dashboard/owner").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: _user(
            UserRole.ACCOUNTS_SALES
        )
        assert client.get("/api/v1/dashboard/owner").status_code == 403
    finally:
        app.dependency_overrides.clear()

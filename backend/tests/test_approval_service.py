from datetime import date
from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.db.base import Base
import app.db.models  # noqa: F401
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.construction_stage import ConstructionStage, StageScope
from app.db.models.contractor_bill import (
    ContractorBill,
    ContractorBillStatus,
    ContractorBillType,
)
from app.db.models.contractor_work_order import ContractorWorkOrder, WorkOrderStatus
from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.models.material import Material
from app.db.models.project import Project, ProjectStatus
from app.db.models.project_milestone import MilestoneStatus, ProjectMilestone
from app.db.models.purchase_order import POStatus, PurchaseOrder
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBill, VendorBillStatus, VendorBillType
from app.db.models.vendor_bill_grn import VendorBillGrn
from app.db.models.vendor_contractor import VendorContractor, VendorType
from app.db.session import get_db
from app.main import app
from app.models.approval import BatchApproveRequest, BatchBillRef, BatchPayRequest
from app.services.approval_service import ApprovalService


def _sqlite_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def _seed_multi_project_fixture(db: Session) -> dict[str, object]:
    owner = User(
        full_name="Rajesh Owner",
        phone="9999000001",
        role=UserRole.OWNER.value,
        password_hash="x",
        assigned_project_ids=[],
        is_active=True,
    )
    project_owner = User(
        full_name="Vikram PO",
        phone="9999000004",
        role=UserRole.PROJECT_OWNER.value,
        password_hash="x",
        assigned_project_ids=[],
        is_active=True,
    )
    sales = User(
        full_name="Priya Sales",
        phone="9999000003",
        role=UserRole.ACCOUNTS_SALES.value,
        password_hash="x",
        assigned_project_ids=[],
        is_active=True,
    )
    engineer = User(
        full_name="Amit Eng",
        phone="9999000002",
        role=UserRole.SITE_ENGINEER.value,
        password_hash="x",
        assigned_project_ids=[],
        is_active=True,
    )
    p1 = Project(
        name="SPR Heights",
        code="SPR-HT",
        plot_address="Ghaziabad",
        total_plot_area_sqft=10000,
        total_floors=3,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
    )
    p2 = Project(
        name="SPR Greens",
        code="SPR-GR",
        plot_address="Indirapuram",
        total_plot_area_sqft=12000,
        total_floors=4,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
    )
    db.add_all([owner, project_owner, sales, engineer, p1, p2])
    db.flush()

    project_owner.assigned_project_ids = [p1.id]

    contractor = VendorContractor(
        name="Sunil Civil Works",
        vendor_type="civil_contractor",
        phone="9810200101",
        is_active=True,
    )
    supplier = VendorContractor(
        name="Mahesh Bricks",
        vendor_type=VendorType.MATERIAL_SUPPLIER.value,
        phone="9810200102",
        is_active=True,
    )
    other_supplier = VendorContractor(
        name="JSR Tiles",
        vendor_type=VendorType.MATERIAL_SUPPLIER.value,
        phone="9810200103",
        is_active=True,
    )
    mat = Material(
        code="MAT-CEM",
        name="Cement 20kg",
        category="Cement",
        unit="bags",
        default_reorder_level=50,
    )
    stage = ConstructionStage(
        name="Foundation",
        scope=StageScope.PROJECT.value,
        sequence_order=1,
    )
    db.add_all([contractor, supplier, other_supplier, mat, stage])
    db.flush()

    floor1 = BuildingFloor(
        project_id=p1.id,
        name="1st Floor",
        floor_type=FloorType.RESIDENTIAL_FLOOR.value,
        floor_number=1,
        sort_order=1,
    )
    db.add(floor1)
    db.flush()

    ms_unverified = ProjectMilestone(
        project_id=p1.id,
        floor_id=floor1.id,
        stage_id=stage.id,
        stage_name="Foundation",
        scope=StageScope.FLOOR.value,
        sequence_order=1,
        completion_percentage=60,
        is_verified=False,
        status=MilestoneStatus.IN_PROGRESS.value,
    )
    wo1 = ContractorWorkOrder(
        work_order_number="WO-HT-0001",
        project_id=p1.id,
        vendor_id=contractor.id,
        scope_description="Civil structure",
        contract_amount=500000,
        retention_percentage=5,
        status=WorkOrderStatus.ACTIVE.value,
    )
    wo2 = ContractorWorkOrder(
        work_order_number="WO-GR-0001",
        project_id=p2.id,
        vendor_id=contractor.id,
        scope_description="Boundary wall",
        contract_amount=300000,
        retention_percentage=5,
        status=WorkOrderStatus.ACTIVE.value,
    )
    po1 = PurchaseOrder(
        po_number="PO-HT-0001",
        project_id=p1.id,
        vendor_id=supplier.id,
        vendor_name=supplier.name,
        material_id=mat.id,
        ordered_quantity=100,
        unit_rate=400,
        status=POStatus.RECEIVED.value,
        created_by_user_id=owner.id,
    )
    po2 = PurchaseOrder(
        po_number="PO-GR-0001",
        project_id=p2.id,
        vendor_id=supplier.id,
        vendor_name=supplier.name,
        material_id=mat.id,
        ordered_quantity=200,
        unit_rate=400,
        status=POStatus.RECEIVED.value,
        created_by_user_id=owner.id,
    )
    db.add_all([ms_unverified, wo1, wo2, po1, po2])
    db.flush()

    grn1 = GoodsReceiptNote(
        grn_number="GRN-HT-0001",
        project_id=p1.id,
        purchase_order_id=po1.id,
        material_id=mat.id,
        received_quantity=100,
        challan_number="CH-1",
        challan_photo_storage_key="k1.jpg",
        challan_photo_filename="k1.jpg",
        challan_photo_content_type="image/jpeg",
        verification_status=GRNVerificationStatus.VERIFIED.value,
        received_by_user_id=engineer.id,
    )
    grn2 = GoodsReceiptNote(
        grn_number="GRN-GR-0001",
        project_id=p2.id,
        purchase_order_id=po2.id,
        material_id=mat.id,
        received_quantity=200,
        challan_number="CH-2",
        challan_photo_storage_key="k2.jpg",
        challan_photo_filename="k2.jpg",
        challan_photo_content_type="image/jpeg",
        verification_status=GRNVerificationStatus.VERIFIED.value,
        received_by_user_id=engineer.id,
    )
    db.add_all([grn1, grn2])
    db.flush()

    # Pending contractor bills: 1 mobilization advance (approvable) + 1 gated milestone bill (blocked)
    cb_pending_ok = ContractorBill(
        bill_number="BILL-HT-0001",
        project_id=p1.id,
        work_order_id=wo1.id,
        vendor_id=contractor.id,
        bill_type=ContractorBillType.ADVANCE.value,
        bill_date=date(2026, 12, 10),
        gross_amount=100000,
        retention_held=0,
        advance_adjusted=0,
        net_payable=100000,
        status=ContractorBillStatus.PENDING_APPROVAL.value,
    )
    cb_pending_blocked = ContractorBill(
        bill_number="BILL-HT-0002",
        project_id=p1.id,
        work_order_id=wo1.id,
        vendor_id=contractor.id,
        linked_milestone_id=ms_unverified.id,
        bill_type=ContractorBillType.MILESTONE_TRANCHE.value,
        bill_date=date(2026, 12, 11),
        gross_amount=50000,
        retention_held=2500,
        advance_adjusted=0,
        net_payable=47500,
        status=ContractorBillStatus.PENDING_APPROVAL.value,
    )
    cb_p2_approved = ContractorBill(
        bill_number="BILL-GR-0001",
        project_id=p2.id,
        work_order_id=wo2.id,
        vendor_id=contractor.id,
        bill_type=ContractorBillType.ADVANCE.value,
        bill_date=date(2026, 12, 12),
        gross_amount=60000,
        retention_held=0,
        advance_adjusted=0,
        net_payable=60000,
        status=ContractorBillStatus.APPROVED.value,
    )

    # Supplier bills across both projects for the SAME supplier + 1 for other_supplier
    vb1 = VendorBill(
        bill_number="VBILL-HT-0001",
        project_id=p1.id,
        vendor_id=supplier.id,
        purchase_order_id=po1.id,
        bill_type=VendorBillType.INVOICE.value,
        vendor_invoice_number="INV-101",
        bill_date=date(2026, 12, 10),
        due_date=date(2026, 12, 20),
        invoiced_quantity=100,
        base_amount=40000,
        gst_amount=0,
        tds_deducted=0,
        debit_note_amount=0,
        advance_adjusted=0,
        net_payable=40000,
        status=VendorBillStatus.PENDING_APPROVAL.value,
        created_by_user_id=sales.id,
    )
    vb2 = VendorBill(
        bill_number="VBILL-GR-0001",
        project_id=p2.id,
        vendor_id=supplier.id,
        purchase_order_id=po2.id,
        bill_type=VendorBillType.INVOICE.value,
        vendor_invoice_number="INV-102",
        bill_date=date(2026, 12, 11),
        due_date=date(2026, 12, 25),
        invoiced_quantity=200,
        base_amount=80000,
        gst_amount=0,
        tds_deducted=0,
        debit_note_amount=0,
        advance_adjusted=0,
        net_payable=80000,
        status=VendorBillStatus.PENDING_APPROVAL.value,
        created_by_user_id=sales.id,
    )
    vb_other = VendorBill(
        bill_number="VBILL-GR-0002",
        project_id=p2.id,
        vendor_id=other_supplier.id,
        purchase_order_id=po2.id,
        bill_type=VendorBillType.ADVANCE.value,
        vendor_invoice_number="ADV-201",
        bill_date=date(2026, 12, 12),
        due_date=date(2026, 12, 31),
        invoiced_quantity=0,
        base_amount=25000,
        gst_amount=0,
        tds_deducted=0,
        debit_note_amount=0,
        advance_adjusted=0,
        net_payable=25000,
        status=VendorBillStatus.APPROVED.value,
        created_by_user_id=sales.id,
    )
    db.add_all([cb_pending_ok, cb_pending_blocked, cb_p2_approved, vb1, vb2, vb_other])
    db.flush()
    db.add_all(
        [
            VendorBillGrn(vendor_bill_id=vb1.id, grn_id=grn1.id, billed_quantity=100),
            VendorBillGrn(vendor_bill_id=vb2.id, grn_id=grn2.id, billed_quantity=200),
        ]
    )
    db.commit()

    return {
        "owner": owner,
        "project_owner": project_owner,
        "sales": sales,
        "engineer": engineer,
        "p1": p1,
        "p2": p2,
        "contractor": contractor,
        "supplier": supplier,
        "cb_pending_ok": cb_pending_ok,
        "cb_pending_blocked": cb_pending_blocked,
        "cb_p2_approved": cb_p2_approved,
        "vb1": vb1,
        "vb2": vb2,
        "vb_other": vb_other,
    }


def test_approvals_queue_multi_project_and_project_owner_scoping() -> None:
    db = _sqlite_session()
    try:
        fx = _seed_multi_project_fixture(db)
        svc = ApprovalService(db)
        owner = fx["owner"]
        po_user = fx["project_owner"]
        p1 = fx["p1"]
        p2 = fx["p2"]

        # Owner sees all 6 bills across both projects
        owner_all = svc.list_queue(owner)  # type: ignore[arg-type]
        assert len(owner_all.accessible_projects) == 2
        assert len(owner_all.items) == 6
        assert owner_all.pending_count == 4
        assert owner_all.ready_to_pay_count == 2

        # Filtering by project_ids returns only project 2
        owner_p2 = svc.list_queue(owner, project_ids=[p2.id])  # type: ignore[arg-type, attr-defined]
        assert {i.project_id for i in owner_p2.items} == {p2.id}

        # Project Owner assigned only to p1 sees only p1 items & gets 403 on p2
        po_queue = svc.list_queue(po_user)  # type: ignore[arg-type]
        assert [p.id for p in po_queue.accessible_projects] == [p1.id]
        assert {i.project_id for i in po_queue.items} == {p1.id}

        with pytest.raises(HTTPException) as exc:
            svc.list_queue(po_user, project_ids=[p2.id])  # type: ignore[arg-type, attr-defined]
        assert exc.value.status_code == 403
    finally:
        db.close()


def test_batch_approve_and_consolidated_cheque_payout_across_projects() -> None:
    db = _sqlite_session()
    try:
        fx = _seed_multi_project_fixture(db)
        svc = ApprovalService(db)
        owner = fx["owner"]
        supplier = fx["supplier"]
        cb_ok = fx["cb_pending_ok"]
        cb_blocked = fx["cb_pending_blocked"]
        vb1 = fx["vb1"]
        vb2 = fx["vb2"]
        vb_other = fx["vb_other"]

        # Batch approve 3 valid bills + 1 stage-locked bill at once
        res = svc.batch_approve(
            BatchApproveRequest(
                items=[
                    BatchBillRef(bill_kind="contractor", bill_id=cb_ok.id),  # type: ignore[attr-defined]
                    BatchBillRef(bill_kind="contractor", bill_id=cb_blocked.id),  # type: ignore[attr-defined]
                    BatchBillRef(bill_kind="vendor", bill_id=vb1.id),  # type: ignore[attr-defined]
                    BatchBillRef(bill_kind="vendor", bill_id=vb2.id),  # type: ignore[attr-defined]
                ]
            ),
            owner,  # type: ignore[arg-type]
        )
        assert res.approved_count == 3
        assert len(res.blocked) == 1
        assert res.blocked[0].bill_number == "BILL-HT-0002"

        # Mixed vendors rejected for consolidated cheque
        with pytest.raises(HTTPException) as mixed_exc:
            svc.batch_pay(
                BatchPayRequest(
                    bill_kind="vendor",
                    vendor_id=supplier.id,  # type: ignore[attr-defined]
                    bill_ids=[vb1.id, vb_other.id],  # type: ignore[attr-defined]
                    payment_date=date(2026, 12, 22),
                    payment_mode="cheque",
                    reference_number="CHQ-9001",
                ),
                owner,  # type: ignore[arg-type]
            )
        assert mixed_exc.value.status_code == 400

        # Consolidated Cheque covering partial ₹70,000 across vb1 (₹40,000) + vb2 (₹80,000) across 2 projects
        pay_res = svc.batch_pay(
            BatchPayRequest(
                bill_kind="vendor",
                vendor_id=supplier.id,  # type: ignore[attr-defined]
                bill_ids=[vb1.id, vb2.id],  # type: ignore[attr-defined]
                payment_date=date(2026, 12, 22),
                payment_mode="cheque",
                reference_number="CHQ-501204",
                total_amount=70000,
                notes="Single cheque for cement across both sites",
            ),
            owner,  # type: ignore[arg-type]
        )
        assert pay_res.total_paid == 70000
        assert pay_res.bills_paid_count == 2
        assert pay_res.reference_number == "CHQ-501204"
        assert len(pay_res.payment_numbers) == 2

        db.refresh(vb1)
        db.refresh(vb2)
        assert vb1.status == VendorBillStatus.PAID.value
        assert vb2.status == VendorBillStatus.PARTIALLY_PAID.value
    finally:
        db.close()


def test_approvals_endpoints_block_accounts_sales_and_site_engineer() -> None:
    db = _sqlite_session()
    try:
        fx = _seed_multi_project_fixture(db)
        active = {"user": fx["sales"]}
        app.dependency_overrides[get_db] = lambda: db
        app.dependency_overrides[get_current_user] = lambda: active["user"]
        client = TestClient(app)

        for restricted in (fx["sales"], fx["engineer"]):
            active["user"] = restricted
            assert client.get("/api/v1/approvals/bills").status_code == 403
            assert (
                client.post(
                    "/api/v1/approvals/batch-approve",
                    json={"items": [{"bill_kind": "vendor", "bill_id": 1}]},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/approvals/batch-pay",
                    json={
                        "bill_kind": "vendor",
                        "vendor_id": 1,
                        "bill_ids": [1],
                        "payment_date": "2026-12-22",
                        "payment_mode": "cheque",
                        "reference_number": "CHQ-1",
                    },
                ).status_code
                == 403
            )

        active["user"] = fx["owner"]
        ok_resp = client.get("/api/v1/approvals/bills")
        assert ok_resp.status_code == 200
        assert ok_resp.json()["pending_count"] == 4
    finally:
        app.dependency_overrides.clear()
        db.close()

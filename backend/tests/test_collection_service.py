from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.buyer import Buyer
from app.db.models.buyer_payment import BuyerPayment
from app.db.models.construction_stage import StageScope
from app.db.models.contractor_payment import ContractorPaymentMode
from app.db.models.demand_letter import DemandLetter, DemandLetterStatus
from app.db.models.payment_plan_template import PaymentPlanType
from app.db.models.project import Project, ProjectStatus
from app.db.models.project_milestone import MilestoneStatus, ProjectMilestone
from app.db.models.unit import Unit, UnitStatus, UnitType
from app.db.models.unit_cost_sheet import UnitCostSheet
from app.db.models.unit_payment_schedule import (
    ScheduleItemStatus,
    UnitPaymentSchedule,
)
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.main import app
from app.models.collection import BuyerKycUpsertRequest, BuyerPaymentCreateRequest
from app.services.collection_service import CollectionService
from app.services.pdf_service import amount_to_indian_words


def _user(role: UserRole = UserRole.ACCOUNTS_SALES) -> User:
    return User(
        id=3,
        full_name="Accounts Lead",
        phone="9999000003",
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


def _floor() -> BuildingFloor:
    return BuildingFloor(
        id=12,
        project_id=1,
        name="2nd Floor",
        floor_type=FloorType.RESIDENTIAL_FLOOR.value,
        floor_number=2,
        sort_order=3,
        total_units_planned=4,
    )


def _unit(status_val: UnitStatus = UnitStatus.BOOKED) -> Unit:
    return Unit(
        id=42,
        project_id=1,
        floor_id=12,
        unit_number="201",
        unit_type=UnitType.THREE_BHK.value,
        carpet_area_sqft=1240.0,
        super_built_up_area_sqft=1580.0,
        facing="North-East",
        rate_per_sqft=6150.0,
        plc_amount=200000.0,
        parking_charges=250000.0,
        status=status_val.value,
        buyer_name_ref="Amit & Neha Gupta",
        floor=_floor(),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def _buyer() -> Buyer:
    return Buyer(
        id=7,
        project_id=1,
        unit_id=42,
        full_name="Amit Gupta",
        phone="9810998877",
        email="amit.gupta@example.com",
        pan_number="ABCPG1234K",
        aadhaar_last4="4321",
        address="Indirapuram, Ghaziabad, UP",
        co_applicant_name="Neha Gupta",
        unit=_unit(),
    )


def test_amount_to_indian_words_formatting() -> None:
    assert (
        amount_to_indian_words(525000.0)
        == "Indian Rupees Five Lakh Twenty Five Thousand Only"
    )
    assert (
        amount_to_indian_words(10000000.0)
        == "Indian Rupees One Crore Only"
    )


def test_trigger_demands_for_milestone_is_idempotent_and_skips_unbooked() -> None:
    mock_db = MagicMock()
    service = CollectionService(mock_db)
    service.projects = MagicMock()
    service.schedules = MagicMock()
    service.units = MagicMock()
    service.buyers = MagicMock()
    service.demands = MagicMock()

    proj = _project()
    ms = ProjectMilestone(
        id=20,
        project_id=1,
        floor_id=12,
        stage_id=5,
        stage_name="Slab Casting",
        scope=StageScope.FLOOR.value,
        sequence_order=305,
        completion_percentage=100,
        status=MilestoneStatus.COMPLETED.value,
        is_verified=True,
        floor=_floor(),
    )
    sched_booked = UnitPaymentSchedule(
        id=100,
        project_id=1,
        unit_id=42,
        cost_sheet_id=10,
        template_id=1,
        sequence_order=5,
        label="On Floor Slab Casting",
        plan_type=PaymentPlanType.CLP.value,
        percentage=15.0,
        amount_due=1500000.0,
        linked_milestone_id=20,
        status=ScheduleItemStatus.PENDING.value,
    )
    sched_unbooked = UnitPaymentSchedule(
        id=101,
        project_id=1,
        unit_id=43,
        cost_sheet_id=11,
        template_id=1,
        sequence_order=5,
        label="On Floor Slab Casting",
        plan_type=PaymentPlanType.CLP.value,
        percentage=15.0,
        amount_due=1500000.0,
        linked_milestone_id=20,
        status=ScheduleItemStatus.PENDING.value,
    )

    service.projects.get.return_value = proj
    service.schedules.list_by_milestone.return_value = [sched_booked, sched_unbooked]
    service.units.get_with_relations.side_effect = [
        _unit(UnitStatus.BOOKED),
        _unit(UnitStatus.AVAILABLE),
    ]
    service.buyers.get_by_unit_id.return_value = _buyer()
    service.demands.get_by_schedule_item_id.return_value = None
    service.demands.count_for_project.return_value = 0
    service.demands.create.side_effect = lambda d: setattr(d, "id", 1) or d

    created = service.trigger_demands_for_milestone(ms, actor=_user(UserRole.OWNER))
    assert len(created) == 1
    assert created[0].demand_number == "DEM-SPR-IH-0001"
    assert created[0].demand_amount == 1500000.0
    service.schedules.update.assert_called_once_with(
        sched_booked, {"status": ScheduleItemStatus.DEMANDED.value}
    )

    # Re-triggering the same milestone finds existing DemandLetter and emits 0 duplicates
    service.units.get_with_relations.side_effect = [_unit(UnitStatus.BOOKED), _unit(UnitStatus.AVAILABLE)]
    service.demands.get_by_schedule_item_id.return_value = created[0]
    retriggered = service.trigger_demands_for_milestone(ms, actor=_user(UserRole.OWNER))
    assert retriggered == []


def test_upsert_buyer_kyc_normalizes_pan() -> None:
    mock_db = MagicMock()
    service = CollectionService(mock_db)
    service.projects = MagicMock()
    service.units = MagicMock()
    service.buyers = MagicMock()

    service.projects.get.return_value = _project()
    service.units.get_with_relations.return_value = _unit()
    service.buyers.get_by_unit_id.side_effect = [None, _buyer()]
    service.buyers.create.side_effect = lambda b: setattr(b, "id", 7) or b

    saved = service.upsert_buyer_kyc(
        1,
        BuyerKycUpsertRequest(
            unit_id=42,
            full_name="Amit Gupta",
            phone="9810998877",
            pan_number="abcpg1234k",
            co_applicant_pan="xyzpg9988m",
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    created_arg = service.buyers.create.call_args[0][0]
    assert created_arg.pan_number == "ABCPG1234K"
    assert created_arg.co_applicant_pan == "XYZPG9988M"
    assert saved.id == 7


def test_record_payment_enforces_balance_cap_and_settles_demand() -> None:
    mock_db = MagicMock()
    service = CollectionService(mock_db)
    service.projects = MagicMock()
    service.units = MagicMock()
    service.cost_sheets = MagicMock()
    service.payments = MagicMock()
    service.demands = MagicMock()
    service.buyers = MagicMock()
    service.schedules = MagicMock()

    unit = _unit(UnitStatus.BOOKED)
    sheet = UnitCostSheet(
        id=10,
        quote_number="CS-SPR-IH-0001",
        project_id=1,
        unit_id=42,
        unit_area_sqft=1580.0,
        base_rate_per_sqft=6150.0,
        effective_rate_per_sqft=6150.0,
        base_price=9717000.0,
        taxable_subtotal=10167000.0,
        gst_percentage=5.0,
        gst_amount=508350.0,
        maintenance_deposit=50000.0,
        total_payable=2000000.0,
        created_by_user_id=3,
    )
    sched_item = UnitPaymentSchedule(
        id=100,
        project_id=1,
        unit_id=42,
        cost_sheet_id=10,
        template_id=1,
        sequence_order=1,
        label="Slab Demand",
        plan_type=PaymentPlanType.CLP.value,
        percentage=25.0,
        amount_due=500000.0,
        status=ScheduleItemStatus.DEMANDED.value,
    )
    demand = DemandLetter(
        id=5,
        demand_number="DEM-SPR-IH-0001",
        project_id=1,
        unit_id=42,
        buyer_id=7,
        schedule_item_id=100,
        milestone_label="2nd Floor · Slab Casting",
        demand_date=date.today() - timedelta(days=20),
        due_date=date.today() - timedelta(days=5),
        demand_amount=500000.0,
        status=DemandLetterStatus.ISSUED.value,
        schedule_item=sched_item,
    )

    service.projects.get.return_value = _project()
    service.units.get_with_relations.return_value = unit
    service.cost_sheets.list_for_unit.return_value = [sheet]
    service.payments.sum_for_unit.return_value = 1600000.0  # 400k remaining
    service.demands.get_with_relations.return_value = demand
    service.buyers.get_by_unit_id.return_value = _buyer()
    service.payments.count_for_project.return_value = 3
    service.payments.sum_for_demand.return_value = 500000.0
    service.payments.create.side_effect = lambda p: setattr(p, "id", 88) or p
    service.payments.get_with_relations.return_value = None

    with pytest.raises(HTTPException) as exc_over:
        service.record_payment(
            1,
            BuyerPaymentCreateRequest(
                unit_id=42,
                demand_letter_id=5,
                payment_date=date.today(),
                amount_received=450000.0,
                payment_mode=ContractorPaymentMode.NEFT_RTGS,
                reference_number="UTR-9911",
            ),
            _user(UserRole.ACCOUNTS_SALES),
        )
    assert exc_over.value.status_code == 400

    pay = service.record_payment(
        1,
        BuyerPaymentCreateRequest(
            unit_id=42,
            demand_letter_id=5,
            payment_date=date.today(),
            amount_received=400000.0,
            payment_mode=ContractorPaymentMode.UPI,
            reference_number="UPI-774422",
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert pay.receipt_number == "RCPT-SPR-IH-0004"
    service.demands.update.assert_called_with(
        demand, {"status": DemandLetterStatus.PAID.value}
    )
    service.schedules.update.assert_called_with(
        sched_item, {"status": ScheduleItemStatus.PAID.value}
    )


def test_demand_and_receipt_pdfs_and_collections_rbac() -> None:
    mock_db = MagicMock()
    service = CollectionService(mock_db)
    service.demands = MagicMock()
    service.payments = MagicMock()
    service.cost_sheets = MagicMock()

    proj = _project()
    unit = _unit()
    buyer = _buyer()
    demand = DemandLetter(
        id=5,
        demand_number="DEM-SPR-IH-0001",
        project_id=1,
        unit_id=42,
        buyer_id=7,
        schedule_item_id=100,
        milestone_label="2nd Floor · Slab Casting",
        demand_date=date.today(),
        due_date=date.today() + timedelta(days=15),
        demand_amount=500000.0,
        status=DemandLetterStatus.ISSUED.value,
        project=proj,
        unit=unit,
        buyer=buyer,
        payments=[],
    )
    payment = BuyerPayment(
        id=88,
        receipt_number="RCPT-SPR-IH-0004",
        project_id=1,
        unit_id=42,
        buyer_id=7,
        demand_letter_id=5,
        payment_date=date.today(),
        amount_received=500000.0,
        payment_mode=ContractorPaymentMode.NEFT_RTGS.value,
        reference_number="UTR-5501",
        bank_name="HDFC Bank",
        recorded_by_user_id=3,
        project=proj,
        unit=unit,
        buyer=buyer,
        demand_letter=demand,
    )
    service.cost_sheets.list_for_unit.return_value = []
    service.payments.sum_for_unit.return_value = 500000.0
    service.demands.get_with_relations.return_value = demand
    service.payments.get_with_relations.return_value = payment

    _, dem_pdf = service.render_demand_letter_pdf(5, _user(UserRole.OWNER))
    assert dem_pdf.startswith(b"%PDF-1.4")
    assert b"DEM-SPR-IH-0001" in dem_pdf
    assert dem_pdf.endswith(b"%%EOF\n")

    _, rcpt_pdf = service.render_payment_receipt_pdf(88, _user(UserRole.ACCOUNTS_SALES))
    assert rcpt_pdf.startswith(b"%PDF-1.4")
    assert b"RCPT-SPR-IH-0004" in rcpt_pdf
    assert b"Five Lakh Only" in rcpt_pdf
    assert rcpt_pdf.endswith(b"%%EOF\n")

    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/collections/projects/1").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: _user(
            UserRole.SITE_ENGINEER
        )
        assert client.get("/api/v1/collections/projects/1").status_code == 403
        assert client.get("/api/v1/collections/demand-letters/5/pdf").status_code == 403
        assert client.get("/api/v1/collections/payments/88/receipt.pdf").status_code == 403
    finally:
        app.dependency_overrides.clear()

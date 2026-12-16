from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.construction_stage import StageScope
from app.db.models.payment_plan_milestone import PaymentPlanMilestone
from app.db.models.payment_plan_template import PaymentPlanTemplate, PaymentPlanType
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
from app.models.sales import (
    AssignUnitPaymentScheduleRequest,
    CostSheetCreateRequest,
    PaymentPlanMilestoneInput,
    PaymentPlanTemplateCreateRequest,
)
from app.services.sales_service import SalesService, compute_cost_sheet_pricing


def _user(role: UserRole = UserRole.ACCOUNTS_SALES) -> User:
    return User(
        id=3,
        full_name="Sales Lead",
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


def _floor(floor_id: int = 12, floor_num: int = 2) -> BuildingFloor:
    return BuildingFloor(
        id=floor_id,
        project_id=1,
        name=f"{floor_num}nd Floor",
        floor_type=FloorType.RESIDENTIAL_FLOOR.value,
        floor_number=floor_num,
        sort_order=floor_num + 1,
        total_units_planned=4,
    )


def _unit() -> Unit:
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
        status=UnitStatus.ON_HOLD.value,
        hold_prospect_name="Priya & Rohit Saxena",
        hold_prospect_phone="9811223344",
        floor=_floor(12, 2),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def test_cost_sheet_pricing_formula_and_persistence() -> None:
    # 1580 * 6000 = 9,480,000 - 180,000 + 200,000 + 250,000 = 9,750,000 taxable
    # GST 5% = 487,500; Maintenance = 75,000 => Total = 10,312,500
    figs = compute_cost_sheet_pricing(
        unit_area_sqft=1580.0,
        effective_rate_per_sqft=6000.0,
        discount_amount=180000.0,
        plc_amount=200000.0,
        parking_charges=250000.0,
        gst_percentage=5.0,
        maintenance_deposit=75000.0,
    )
    assert figs["base_price"] == 9480000.0
    assert figs["taxable_subtotal"] == 9750000.0
    assert figs["gst_amount"] == 487500.0
    assert figs["total_payable"] == 10312500.0

    mock_db = MagicMock()
    service = SalesService(mock_db)
    service.units = MagicMock()
    service.projects = MagicMock()
    service.cost_sheets = MagicMock()

    unit = _unit()
    proj = _project()
    service.units.get_with_relations.return_value = unit
    service.projects.get.return_value = proj
    service.cost_sheets.count_for_project.return_value = 0
    service.cost_sheets.create.side_effect = lambda cs: (
        setattr(cs, "id", 10)
        or setattr(cs, "unit", unit)
        or setattr(cs, "project", proj)
        or setattr(cs, "created_at", datetime.now(timezone.utc))
        or cs
    )
    service.cost_sheets.get_with_relations.return_value = None

    created = service.create_cost_sheet(
        42,
        CostSheetCreateRequest(
            negotiated_rate_per_sqft=6000.0,
            discount_amount=180000.0,
            maintenance_deposit=75000.0,
            gst_percentage=5.0,
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert created.quote_number == "CS-SPR-IH-0001"
    assert created.prospect_name == "Priya & Rohit Saxena"
    assert created.total_payable == 10312500.0


def test_create_payment_plan_template_validates_100_percent() -> None:
    mock_db = MagicMock()
    service = SalesService(mock_db)
    service.templates = MagicMock()
    service.templates.get_by_name.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.create_payment_plan_template(
            PaymentPlanTemplateCreateRequest(
                name="Broken Plan",
                plan_type=PaymentPlanType.TIME_LINKED,
                milestones=[
                    PaymentPlanMilestoneInput(
                        label="Booking", percentage=40.0, days_from_booking=0
                    ),
                    PaymentPlanMilestoneInput(
                        label="Possession", percentage=50.0, days_from_booking=60
                    ),
                ],
            ),
            _user(UserRole.OWNER),
        )
    assert exc.value.status_code == 400
    assert "100%" in exc.value.detail

    service.templates.create.side_effect = lambda t: setattr(t, "id", 8) or t
    service.templates.get_with_milestones.return_value = None
    tpl = service.create_payment_plan_template(
        PaymentPlanTemplateCreateRequest(
            name="Custom 50:50 Plan",
            plan_type=PaymentPlanType.TIME_LINKED,
            milestones=[
                PaymentPlanMilestoneInput(
                    label="Booking", percentage=50.0, days_from_booking=0
                ),
                PaymentPlanMilestoneInput(
                    label="Handover", percentage=50.0, days_from_booking=45
                ),
            ],
        ),
        _user(UserRole.OWNER),
    )
    assert tpl.id == 8
    assert len(tpl.milestones) == 2


def test_assign_clp_schedule_links_floor_and_project_milestones_and_sums_exact_total() -> None:
    mock_db = MagicMock()
    service = SalesService(mock_db)
    service.units = MagicMock()
    service.cost_sheets = MagicMock()
    service.templates = MagicMock()
    service.schedules = MagicMock()
    service.milestones = MagicMock()

    unit = _unit()
    proj = _project()
    sheet = UnitCostSheet(
        id=10,
        quote_number="CS-SPR-IH-0001",
        project_id=1,
        unit_id=42,
        unit_area_sqft=1580.0,
        base_rate_per_sqft=6150.0,
        effective_rate_per_sqft=6150.0,
        base_price=9717000.0,
        discount_amount=0.0,
        plc_amount=200000.0,
        parking_charges=250000.0,
        taxable_subtotal=10167000.0,
        gst_percentage=5.0,
        gst_amount=508350.0,
        maintenance_deposit=50000.0,
        total_payable=10725350.33,
        created_by_user_id=3,
        project=proj,
        unit=unit,
        created_at=datetime.now(timezone.utc),
    )

    tpl = PaymentPlanTemplate(
        id=1,
        name="Flexi 30:40:30 CLP",
        plan_type=PaymentPlanType.CLP.value,
        is_default=True,
        is_active=True,
        milestones=[
            PaymentPlanMilestone(
                id=1, sequence_order=1, label="At Booking", percentage=30.0, days_from_booking=0
            ),
            PaymentPlanMilestone(
                id=2,
                sequence_order=2,
                label="On 2nd Floor Slab",
                percentage=40.0,
                construction_stage_name="Slab Casting",
            ),
            PaymentPlanMilestone(
                id=3,
                sequence_order=3,
                label="At Handover",
                percentage=30.0,
                construction_stage_name="Handover",
            ),
        ],
    )

    m_slab_floor1 = ProjectMilestone(
        id=101,
        project_id=1,
        floor_id=11,
        stage_id=5,
        stage_name="Slab Casting",
        scope=StageScope.FLOOR.value,
        sequence_order=205,
        completion_percentage=100,
        status=MilestoneStatus.COMPLETED.value,
        is_verified=True,
    )
    m_slab_floor2 = ProjectMilestone(
        id=102,
        project_id=1,
        floor_id=12,  # Matches Unit 201!
        stage_id=5,
        stage_name="Slab Casting",
        scope=StageScope.FLOOR.value,
        sequence_order=305,
        completion_percentage=65,
        status=MilestoneStatus.IN_PROGRESS.value,
        is_verified=False,
        floor=_floor(12, 2),
    )
    m_handover = ProjectMilestone(
        id=103,
        project_id=1,
        floor_id=None,
        stage_id=15,
        stage_name="Handover",
        scope=StageScope.PROJECT.value,
        sequence_order=999,
        completion_percentage=0,
        status=MilestoneStatus.NOT_STARTED.value,
        is_verified=False,
    )

    service.units.get_with_relations.return_value = unit
    service.cost_sheets.get_with_relations.return_value = sheet
    service.templates.get_with_milestones.return_value = tpl
    service.schedules.list_for_unit.return_value = []
    service.milestones.list_for_project.return_value = [
        m_slab_floor1,
        m_slab_floor2,
        m_handover,
    ]
    service.schedules.replace_unit_schedule.side_effect = lambda _uid, items: items

    assigned = service.assign_payment_schedule(
        42,
        AssignUnitPaymentScheduleRequest(
            template_id=1, cost_sheet_id=10, booking_date=date(2026, 12, 16)
        ),
        _user(UserRole.ACCOUNTS_SALES),
    )
    assert len(assigned) == 3
    assert assigned[0].linked_milestone_id is None
    assert assigned[0].target_due_date == date(2026, 12, 16)
    assert assigned[1].linked_milestone_id == 102  # Exact unit floor match!
    assert assigned[2].linked_milestone_id == 103
    assert round(sum(item.amount_due for item in assigned), 2) == 10725350.33


def test_render_cost_sheet_pdf_returns_valid_pdf_bytes() -> None:
    mock_db = MagicMock()
    service = SalesService(mock_db)
    service.cost_sheets = MagicMock()
    service.schedules = MagicMock()

    unit = _unit()
    proj = _project()
    sheet = UnitCostSheet(
        id=10,
        quote_number="CS-SPR-IH-0001",
        project_id=1,
        unit_id=42,
        prospect_name="Priya & Rohit Saxena",
        unit_area_sqft=1580.0,
        base_rate_per_sqft=6150.0,
        effective_rate_per_sqft=6000.0,
        base_price=9480000.0,
        discount_amount=180000.0,
        plc_amount=200000.0,
        parking_charges=250000.0,
        taxable_subtotal=9750000.0,
        gst_percentage=5.0,
        gst_amount=487500.0,
        maintenance_deposit=75000.0,
        total_payable=10312500.0,
        created_by_user_id=3,
        project=proj,
        unit=unit,
        created_at=datetime.now(timezone.utc),
    )
    tpl = PaymentPlanTemplate(
        id=1,
        name="Flexi 30:40:30 CLP",
        plan_type=PaymentPlanType.CLP.value,
        is_default=True,
        is_active=True,
    )
    sched = UnitPaymentSchedule(
        id=1,
        project_id=1,
        unit_id=42,
        cost_sheet_id=10,
        template_id=1,
        sequence_order=1,
        label="At Booking",
        plan_type=PaymentPlanType.CLP.value,
        percentage=30.0,
        amount_due=3093750.0,
        target_due_date=date(2026, 12, 16),
        status=ScheduleItemStatus.PENDING.value,
        template=tpl,
    )

    service.cost_sheets.get_with_relations.return_value = sheet
    service.schedules.list_for_cost_sheet.return_value = [sched]

    _, pdf_bytes = service.render_cost_sheet_pdf(10, _user(UserRole.OWNER))
    assert pdf_bytes.startswith(b"%PDF-1.4")
    assert b"SPR INFRA HOMES" in pdf_bytes
    assert b"CS-SPR-IH-0001" in pdf_bytes
    assert b"Flexi 30:40:30 CLP" in pdf_bytes
    assert pdf_bytes.endswith(b"%%EOF\n")


def test_sales_endpoints_block_site_engineer_and_require_auth() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/sales/payment-plans").status_code == 401
        assert client.get("/api/v1/sales/cost-sheets/1/pdf").status_code == 401

        app.dependency_overrides[get_current_user] = lambda: _user(
            UserRole.SITE_ENGINEER
        )
        assert client.get("/api/v1/sales/payment-plans").status_code == 403
        assert client.get("/api/v1/sales/units/42").status_code == 403
        assert client.get("/api/v1/sales/cost-sheets/1/pdf").status_code == 403
    finally:
        app.dependency_overrides.clear()

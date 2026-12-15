from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.project import Project, ProjectStatus
from app.db.models.unit import Unit, UnitStatus, UnitType
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.main import app
from app.models.unit import (
    UnitCreateRequest,
    UnitFloorBatchCreateRequest,
    UnitHoldRequest,
    UnitTransitionRequest,
    UnitUpdateRequest,
)
from app.services.unit_service import UnitService


def _user(role: UserRole = UserRole.OWNER, user_id: int = 1) -> User:
    return User(
        id=user_id,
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


def _floor(
    floor_id: int = 2,
    floor_type: FloorType = FloorType.RESIDENTIAL_FLOOR,
    floor_number: int = 1,
    sort_order: int = 2,
    name: str = "1st Floor",
) -> BuildingFloor:
    return BuildingFloor(
        id=floor_id,
        project_id=1,
        name=name,
        floor_type=floor_type.value,
        floor_number=floor_number,
        sort_order=sort_order,
        total_units_planned=4,
    )


def _unit(
    unit_id: int = 10,
    status: UnitStatus = UnitStatus.AVAILABLE,
    hold_expires_at: datetime | None = None,
    hold_prospect_name: str | None = None,
    floor: BuildingFloor | None = None,
) -> Unit:
    now = datetime.now(timezone.utc)
    return Unit(
        id=unit_id,
        project_id=1,
        floor_id=floor.id if floor else 2,
        floor=floor or _floor(),
        unit_number="101",
        unit_type=UnitType.THREE_BHK.value,
        carpet_area_sqft=1240.0,
        super_built_up_area_sqft=1580.0,
        facing="North-East",
        rate_per_sqft=6150.0,
        plc_amount=200000.0,
        parking_charges=250000.0,
        status=status.value,
        hold_expires_at=hold_expires_at,
        hold_prospect_name=hold_prospect_name,
        created_at=now,
        updated_at=now,
    )


def test_create_unit_rejects_non_sellable_floor_and_duplicates() -> None:
    db = MagicMock()
    service = UnitService(db)
    owner = _user(UserRole.OWNER)

    service.projects.get = MagicMock(return_value=_project())
    service.floors.get = MagicMock(
        return_value=_floor(
            floor_id=1,
            floor_type=FloorType.STILT_BASEMENT,
            floor_number=0,
            sort_order=0,
            name="Stilt / Basement",
        )
    )

    with pytest.raises(HTTPException) as exc:
        service.create_unit(
            1,
            UnitCreateRequest(
                floor_id=1,
                unit_number="B-01",
                unit_type=UnitType.ONE_BHK,
                carpet_area_sqft=500.0,
                super_built_up_area_sqft=650.0,
            ),
            owner,
        )
    assert exc.value.status_code == 400

    service.floors.get = MagicMock(return_value=_floor())
    service.units.get_by_project_and_number = MagicMock(return_value=_unit())
    with pytest.raises(HTTPException) as dup_exc:
        service.create_unit(
            1,
            UnitCreateRequest(
                floor_id=2,
                unit_number="101",
                unit_type=UnitType.THREE_BHK,
                carpet_area_sqft=1240.0,
                super_built_up_area_sqft=1580.0,
            ),
            owner,
        )
    assert dup_exc.value.status_code == 409


def test_batch_create_units_generates_sequential_numbers() -> None:
    db = MagicMock()
    service = UnitService(db)
    sales = _user(UserRole.ACCOUNTS_SALES)

    service.projects.get = MagicMock(return_value=_project())
    service.floors.get = MagicMock(return_value=_floor(floor_id=3, floor_number=2, sort_order=3, name="2nd Floor"))
    service.units.get_by_project_and_number = MagicMock(return_value=None)
    service.units.create_many = MagicMock(side_effect=lambda items: items)
    service.units.get_with_relations = MagicMock(return_value=None)

    created = service.batch_create_units(
        1,
        UnitFloorBatchCreateRequest(
            floor_id=3,
            prefix="2",
            start_number=1,
            count=3,
            pad_width=2,
            unit_type=UnitType.THREE_BHK,
            carpet_area_sqft=1200.0,
            super_built_up_area_sqft=1550.0,
            rate_per_sqft=6100.0,
        ),
        sales,
    )
    assert [u.unit_number for u in created] == ["201", "202", "203"]


def test_hold_auto_expiry_and_anti_double_booking_lock() -> None:
    db = MagicMock()
    service = UnitService(db)
    sales = _user(UserRole.ACCOUNTS_SALES, user_id=3)

    # Active non-expired hold blocks another hold or booking with 409 Conflict
    active_hold_unit = _unit(
        status=UnitStatus.ON_HOLD,
        hold_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        hold_prospect_name="Priya Saxena",
    )
    service.units.get_for_update = MagicMock(return_value=active_hold_unit)
    with pytest.raises(HTTPException) as exc:
        service.place_hold(
            10,
            UnitHoldRequest(prospect_name="Another Buyer", hold_hours=48),
            sales,
        )
    assert exc.value.status_code == 409
    service.units.get_for_update.assert_called_once_with(10)

    # Expired hold automatically reverts inline and allows placing a fresh hold
    expired_hold_unit = _unit(
        status=UnitStatus.ON_HOLD,
        hold_expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        hold_prospect_name="Old Prospect",
    )
    service.units.get_for_update = MagicMock(return_value=expired_hold_unit)
    service.units.get_with_relations = MagicMock(return_value=expired_hold_unit)

    updated = service.place_hold(
        10,
        UnitHoldRequest(
            prospect_name="Fresh Buyer",
            prospect_phone="9811000011",
            hold_hours=48,
        ),
        sales,
    )
    assert updated.status == UnitStatus.ON_HOLD.value
    assert updated.hold_prospect_name == "Fresh Buyer"
    assert updated.hold_placed_by_user_id == 3
    db.commit.assert_called_once()


def test_unit_lifecycle_transitions_and_edit_guardrails() -> None:
    db = MagicMock()
    service = UnitService(db)
    sales = _user(UserRole.ACCOUNTS_SALES, user_id=3)
    owner = _user(UserRole.OWNER, user_id=1)

    held_unit = _unit(
        status=UnitStatus.ON_HOLD,
        hold_expires_at=datetime.now(timezone.utc) + timedelta(hours=12),
        hold_prospect_name="Ankit Garg",
    )
    service.units.get_for_update = MagicMock(return_value=held_unit)
    service.units.get_with_relations = MagicMock(return_value=held_unit)

    # Cannot jump directly to SOLD from ON_HOLD
    with pytest.raises(HTTPException) as bad_jump:
        service.transition_status(
            10,
            UnitTransitionRequest(target_status=UnitStatus.SOLD),
            owner,
        )
    assert bad_jump.value.status_code == 400

    # ON_HOLD -> BOOKED inherits prospect name and clears hold metadata
    booked = service.transition_status(
        10,
        UnitTransitionRequest(target_status=UnitStatus.BOOKED),
        sales,
    )
    assert booked.status == UnitStatus.BOOKED.value
    assert booked.buyer_name_ref == "Ankit Garg"
    assert booked.hold_expires_at is None

    # Core pricing/dimension edits blocked on BOOKED unit
    with pytest.raises(HTTPException) as edit_blocked:
        service.update_unit(10, UnitUpdateRequest(rate_per_sqft=7000.0), owner)
    assert edit_blocked.value.status_code == 409

    # Sales cannot cancel a BOOKED unit (Owner only)
    with pytest.raises(HTTPException) as cancel_forbidden:
        service.transition_status(
            10,
            UnitTransitionRequest(target_status=UnitStatus.AVAILABLE),
            sales,
        )
    assert cancel_forbidden.value.status_code == 403

    # BOOKED -> SOLD succeeds
    sold = service.transition_status(
        10,
        UnitTransitionRequest(target_status=UnitStatus.SOLD),
        owner,
    )
    assert sold.status == UnitStatus.SOLD.value
    assert sold.sold_at is not None


def test_matrix_aggregates_floors_top_down_and_filters() -> None:
    db = MagicMock()
    service = UnitService(db)
    owner = _user(UserRole.OWNER)

    f1 = _floor(floor_id=2, floor_type=FloorType.GROUND_SHOPS, floor_number=0, sort_order=1, name="Ground Floor Shops")
    f2 = _floor(floor_id=3, floor_type=FloorType.RESIDENTIAL_FLOOR, floor_number=1, sort_order=2, name="1st Floor")
    u1 = _unit(unit_id=1, status=UnitStatus.AVAILABLE, floor=f1)
    u1.unit_number = "G-01"
    u1.unit_type = UnitType.SHOP.value
    u1.facing = "Main Road"
    u2 = _unit(unit_id=2, status=UnitStatus.BOOKED, floor=f2)
    u2.unit_number = "101"

    service.projects.get = MagicMock(return_value=_project())
    service.units.release_expired_holds = MagicMock(return_value=1)
    service.units.list_for_project = MagicMock(return_value=[u2, u1])
    service.floors.list_for_project = MagicMock(return_value=[f1, f2])

    matrix = service.get_project_unit_matrix(
        project_id=1,
        user=owner,
        status_filter=UnitStatus.BOOKED,
    )
    assert matrix.auto_released_holds_count == 1
    assert matrix.summary.total_units == 2
    assert matrix.summary.available_count == 1
    assert matrix.summary.booked_count == 1
    # Top-down order: 1st Floor (sort_order=2) before Ground Floor Shops (sort_order=1)
    assert [fg.floor_name for fg in matrix.floors] == ["1st Floor", "Ground Floor Shops"]
    assert len(matrix.floors[0].units) == 1
    assert len(matrix.floors[1].units) == 0


def test_site_engineer_forbidden_on_unit_matrix_service_and_routes() -> None:
    db = MagicMock()
    engineer = _user(UserRole.SITE_ENGINEER, user_id=2)

    service = UnitService(db)
    with pytest.raises(HTTPException) as exc:
        service.get_project_unit_matrix(1, engineer)
    assert exc.value.status_code == 403

    app.dependency_overrides[get_current_user] = lambda: engineer
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/units/projects/1").status_code == 403
        assert (
            client.post(
                "/api/v1/units/10/hold",
                json={"prospect_name": "Test Buyer", "hold_hours": 48},
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/units/10/transition",
                json={"target_status": "booked", "buyer_name_ref": "Test Buyer"},
            ).status_code
            == 403
        )
    finally:
        app.dependency_overrides.clear()

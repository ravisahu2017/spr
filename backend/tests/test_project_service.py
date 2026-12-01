from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.project import Project, ProjectStatus
from app.db.models.user import User, UserRole
from app.db.seed import seed_master_data
from app.db.seed_data import (
    SAMPLE_GHAZIABAD_PROJECTS,
    STANDARD_CONSTRUCTION_STAGES,
    STANDARD_MATERIALS_CATALOG,
)
from app.db.session import get_db
from app.main import app
from app.models.project import BuildingFloorCreateRequest, ProjectCreateRequest
from app.services.project_service import ProjectService, build_standard_floors


def _make_user(
    role: UserRole = UserRole.OWNER, assigned_project_ids: list[int] | None = None
) -> User:
    return User(
        id=1,
        full_name="Test User",
        phone="9999000001",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=assigned_project_ids or [],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def _make_project(project_id: int = 1) -> Project:
    now = datetime.now(timezone.utc)
    project = Project(
        id=project_id,
        name="SPR Imperial Heights",
        code="SPR-IH",
        plot_address="Plot B-14, Indirapuram, Ghaziabad",
        total_plot_area_sqft=18500.0,
        total_floors=3,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
        created_at=now,
        updated_at=now,
    )
    project.floors = [
        BuildingFloor(
            id=1,
            project_id=project_id,
            name="Stilt / Basement",
            floor_type=FloorType.STILT_BASEMENT.value,
            floor_number=-1,
            sort_order=0,
            total_units_planned=0,
            created_at=now,
            updated_at=now,
        )
    ]
    return project


def test_build_standard_floors_hierarchy() -> None:
    floors = build_standard_floors(
        project_id=5,
        total_floors=3,
        include_stilt_basement=True,
        include_ground_shops=True,
        default_units_per_floor=4,
    )
    names = [f.name for f in floors]
    assert names == [
        "Stilt / Basement",
        "Ground Floor Shops",
        "1st Floor",
        "2nd Floor",
        "3rd Floor",
    ]
    assert [f.floor_number for f in floors] == [-1, 0, 1, 2, 3]
    assert [f.sort_order for f in floors] == [0, 1, 2, 3, 4]


def test_create_project_requires_owner_and_auto_generates_floors() -> None:
    mock_db = MagicMock()
    service = ProjectService(mock_db)
    service.projects = MagicMock()
    service.floors = MagicMock()

    engineer = _make_user(role=UserRole.SITE_ENGINEER)
    payload = ProjectCreateRequest(
        name="SPR Test",
        code="spr-test",
        plot_address="Sector 15, Vasundhara, Ghaziabad",
        total_plot_area_sqft=10000.0,
        total_floors=2,
    )

    with pytest.raises(HTTPException) as exc:
        service.create_project(payload, engineer)
    assert exc.value.status_code == 403

    owner = _make_user(role=UserRole.OWNER)
    created_project = _make_project(project_id=7)
    service.projects.get_by_code.return_value = None
    service.projects.get_by_name.return_value = None
    service.projects.create.return_value = created_project
    service.projects.get_with_floors.return_value = created_project

    result = service.create_project(payload, owner)
    assert result.id == 7
    service.floors.create_many.assert_called_once()
    generated_floors = service.floors.create_many.call_args[0][0]
    assert len(generated_floors) == 4


def test_site_engineer_project_assignment_enforced() -> None:
    mock_db = MagicMock()
    service = ProjectService(mock_db)
    service.projects = MagicMock()
    service.projects.get_with_floors.return_value = _make_project(project_id=1)

    engineer = _make_user(role=UserRole.SITE_ENGINEER, assigned_project_ids=[2])
    with pytest.raises(HTTPException) as exc:
        service.get_project(1, engineer)
    assert exc.value.status_code == 403

    assigned_engineer = _make_user(role=UserRole.SITE_ENGINEER, assigned_project_ids=[1])
    assert service.get_project(1, assigned_engineer).id == 1


def test_add_floor_prevents_duplicate_name() -> None:
    mock_db = MagicMock()
    service = ProjectService(mock_db)
    service.projects = MagicMock()
    service.floors = MagicMock()
    service.projects.get.return_value = _make_project(1)
    service.floors.get_by_project_and_name.return_value = BuildingFloor(
        id=1,
        project_id=1,
        name="Terrace",
        floor_type=FloorType.TERRACE.value,
        floor_number=4,
        sort_order=4,
        total_units_planned=0,
    )

    with pytest.raises(HTTPException) as exc:
        service.add_floor(
            1,
            BuildingFloorCreateRequest(
                name="Terrace",
                floor_type=FloorType.TERRACE,
                floor_number=4,
                sort_order=4,
            ),
            _make_user(UserRole.OWNER),
        )
    assert exc.value.status_code == 409


def test_projects_endpoints_rbac_and_serialization() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        app.dependency_overrides[get_current_user] = lambda: _make_user(
            UserRole.ACCOUNTS_SALES
        )
        res = client.post(
            "/api/v1/projects",
            json={
                "name": "Unauthorized Project",
                "code": "UNAUTH",
                "plot_address": "Ghaziabad",
                "total_plot_area_sqft": 5000,
                "total_floors": 2,
            },
        )
        assert res.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_seed_master_data_is_idempotent() -> None:
    mock_db = MagicMock()
    with (
        patch("app.db.seed.AuthService") as mock_auth_cls,
        patch("app.db.seed.ProjectRepository") as mock_proj_repo_cls,
        patch("app.db.seed.BuildingFloorRepository") as mock_floor_repo_cls,
        patch("app.db.seed.ConstructionService") as mock_const_cls,
        patch("app.db.seed.InventoryService") as mock_inv_cls,
        patch("app.db.seed.ContractorService") as mock_cont_cls,
        patch("app.db.seed._seed_sample_construction_progress", return_value=0),
        patch("app.db.seed._seed_sample_inventory", return_value=0),
        patch("app.db.seed._seed_sample_contractors", return_value=0),
    ):
        mock_proj_repo = mock_proj_repo_cls.return_value
        mock_floor_repo = mock_floor_repo_cls.return_value
        mock_const = mock_const_cls.return_value
        mock_inv = mock_inv_cls.return_value
        mock_cont = mock_cont_cls.return_value
        mock_const.ensure_default_stages.return_value = [MagicMock()] * len(
            STANDARD_CONSTRUCTION_STAGES
        )
        mock_inv.ensure_default_materials.return_value = [MagicMock()] * len(
            STANDARD_MATERIALS_CATALOG
        )
        mock_cont.ensure_default_vendors.return_value = [MagicMock()] * 4
        mock_const.milestones.list_for_project.return_value = []
        mock_const.initialize_project_milestones.return_value = [MagicMock()]

        mock_proj_repo.get_by_code.return_value = None
        mock_proj_repo.create.side_effect = lambda p: setattr(p, "id", 1) or p

        summary = seed_master_data(mock_db)
        assert summary["projects_created"] == len(SAMPLE_GHAZIABAD_PROJECTS)
        assert summary["stages_catalog_count"] == len(STANDARD_CONSTRUCTION_STAGES)
        assert summary["materials_catalog_count"] == len(STANDARD_MATERIALS_CATALOG)
        mock_auth_cls.return_value.seed_default_dev_users.assert_called_once()
        assert mock_floor_repo.create_many.call_count == len(SAMPLE_GHAZIABAD_PROJECTS)

        mock_proj_repo.get_by_code.return_value = _make_project(1)
        mock_const.milestones.list_for_project.return_value = [MagicMock()]
        second_summary = seed_master_data(mock_db)
        assert second_summary["projects_created"] == 0
        assert second_summary["floors_created"] == 0
        assert second_summary["milestones_created"] == 0

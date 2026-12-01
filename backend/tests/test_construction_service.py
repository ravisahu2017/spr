from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.construction_stage import ConstructionStage, StageScope
from app.db.models.project import Project, ProjectStatus
from app.db.models.project_milestone import MilestoneStatus, ProjectMilestone
from app.db.models.site_photo import SitePhoto
from app.db.models.site_progress_log import SiteProgressLog
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.main import app
from app.models.construction import SiteProgressLogCreateRequest
from app.services.construction_service import ConstructionService
from app.services.storage_service import LocalStorageService


def _user(role: UserRole = UserRole.SITE_ENGINEER, uid: int = 2) -> User:
    return User(
        id=uid,
        full_name="Test Staff",
        phone="9999000002",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def _milestone(
    completion: int = 0, is_verified: bool = False, project_id: int = 1
) -> ProjectMilestone:
    now = datetime.now(timezone.utc)
    return ProjectMilestone(
        id=11,
        project_id=project_id,
        floor_id=3,
        stage_id=5,
        stage_name="Slab Casting",
        scope=StageScope.FLOOR.value,
        sequence_order=205,
        completion_percentage=completion,
        status=MilestoneStatus.NOT_STARTED.value,
        is_verified=is_verified,
        floor=BuildingFloor(
            id=3,
            project_id=project_id,
            name="1st Floor",
            floor_type=FloorType.RESIDENTIAL_FLOOR.value,
            floor_number=1,
            sort_order=2,
            total_units_planned=4,
            created_at=now,
            updated_at=now,
        ),
        created_at=now,
        updated_at=now,
    )


def test_initialize_project_milestones_skips_terrace_for_floor_stages() -> None:
    mock_db = MagicMock()
    service = ConstructionService(mock_db)
    service.projects = MagicMock()
    service.stages = MagicMock()
    service.milestones = MagicMock()

    project = Project(
        id=1,
        name="SPR Test",
        code="SPR-T",
        plot_address="Ghaziabad",
        total_plot_area_sqft=10000,
        total_floors=1,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
    )
    project.floors = [
        BuildingFloor(
            id=1,
            project_id=1,
            name="1st Floor",
            floor_type=FloorType.RESIDENTIAL_FLOOR.value,
            floor_number=1,
            sort_order=1,
            total_units_planned=4,
        ),
        BuildingFloor(
            id=2,
            project_id=1,
            name="Terrace",
            floor_type=FloorType.TERRACE.value,
            floor_number=2,
            sort_order=2,
            total_units_planned=0,
        ),
    ]
    service.projects.get_with_floors.return_value = project
    service.stages.list_ordered.return_value = [
        ConstructionStage(
            id=1, name="Excavation", scope=StageScope.PROJECT.value, sequence_order=1
        ),
        ConstructionStage(
            id=2, name="Slab Casting", scope=StageScope.FLOOR.value, sequence_order=5
        ),
    ]
    service.milestones.find_existing.return_value = None
    service.milestones.list_for_project.return_value = []

    service.initialize_project_milestones(1)
    created_batch = service.milestones.create_many.call_args[0][0]
    assert len(created_batch) == 2
    assert created_batch[0].floor_id is None
    assert created_batch[1].floor_id == 1


def test_log_progress_rbac_and_verified_milestone_protection() -> None:
    mock_db = MagicMock()
    service = ConstructionService(mock_db)
    service.milestones = MagicMock()
    service.logs = MagicMock()

    payload = SiteProgressLogCreateRequest(
        milestone_id=11,
        log_date=date.today(),
        completion_percentage=100,
        masons_count=10,
        helpers_count=15,
        notes="Slab completed",
    )

    with pytest.raises(HTTPException) as exc_sales:
        service.log_progress(1, payload, _user(UserRole.ACCOUNTS_SALES))
    assert exc_sales.value.status_code == 403

    verified_milestone = _milestone(completion=100, is_verified=True)
    service.milestones.get_with_floor.return_value = verified_milestone
    with pytest.raises(HTTPException) as exc_verified:
        service.log_progress(1, payload, _user(UserRole.SITE_ENGINEER))
    assert exc_verified.value.status_code == 403

    unverified = _milestone(completion=40, is_verified=False)
    service.milestones.get_with_floor.return_value = unverified
    service.logs.create.side_effect = lambda log: setattr(log, "id", 55) or log
    service.logs.get_with_relations.return_value = None

    created_log = service.log_progress(1, payload, _user(UserRole.SITE_ENGINEER))
    assert created_log.completion_percentage == 100
    assert created_log.masons_count == 10
    update_dict = service.milestones.update.call_args[0][1]
    assert update_dict["status"] == MilestoneStatus.COMPLETED.value
    assert update_dict["completed_at"] is not None


def test_verify_milestone_requires_owner_and_100_percent() -> None:
    mock_db = MagicMock()
    service = ConstructionService(mock_db)
    service.milestones = MagicMock()

    with pytest.raises(HTTPException) as exc_eng:
        service.verify_milestone(1, 11, _user(UserRole.SITE_ENGINEER))
    assert exc_eng.value.status_code == 403

    service.milestones.get_with_floor.return_value = _milestone(completion=80)
    with pytest.raises(HTTPException) as exc_incomplete:
        service.verify_milestone(1, 11, _user(UserRole.OWNER))
    assert exc_incomplete.value.status_code == 400

    service.milestones.get_with_floor.return_value = _milestone(completion=100)
    service.verify_milestone(1, 11, _user(UserRole.OWNER))
    verify_args = service.milestones.update.call_args[0][1]
    assert verify_args["is_verified"] is True


def test_upload_and_download_site_photo(local_storage: LocalStorageService) -> None:
    mock_db = MagicMock()
    service = ConstructionService(mock_db)
    service.logs = MagicMock()
    service.photos = MagicMock()
    now = datetime.now(timezone.utc)

    service.logs.get_with_relations.return_value = SiteProgressLog(
        id=9,
        project_id=1,
        milestone_id=11,
        logged_by_user_id=2,
        log_date=date.today(),
        completion_percentage=75,
        created_at=now,
        updated_at=now,
    )
    service.photos.create.side_effect = lambda p: setattr(p, "id", 77) or p

    with pytest.raises(HTTPException) as exc_bad_type:
        service.upload_log_photo(
            9, "doc.pdf", "application/pdf", b"%PDF", None, _user(), local_storage
        )
    assert exc_bad_type.value.status_code == 400

    photo = service.upload_log_photo(
        9,
        "slab_progress.jpg",
        "image/jpeg",
        b"fake-jpeg-bytes",
        "1st floor slab reinforcement",
        _user(),
        local_storage,
    )
    assert photo.id == 77
    assert local_storage.exists(photo.storage_key)

    service.photos.get.return_value = photo
    fetched, content = service.get_photo_bytes(77, _user(), local_storage)
    assert fetched is photo
    assert content == b"fake-jpeg-bytes"


def test_construction_photo_endpoint_requires_auth() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/construction/stages").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: _user(UserRole.ACCOUNTS_SALES)
        res = client.post(
            "/api/v1/construction/projects/1/logs",
            json={
                "milestone_id": 11,
                "log_date": str(date.today()),
                "completion_percentage": 50,
            },
        )
        assert res.status_code == 403
    finally:
        app.dependency_overrides.clear()

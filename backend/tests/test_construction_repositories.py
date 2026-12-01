from datetime import date, datetime, timezone
from unittest.mock import MagicMock

from app.db.models.construction_stage import ConstructionStage, StageScope
from app.db.models.project_milestone import MilestoneStatus, ProjectMilestone
from app.db.models.site_photo import SitePhoto
from app.db.models.site_progress_log import SiteProgressLog
from app.db.repositories.construction_stage_repository import ConstructionStageRepository
from app.db.repositories.project_milestone_repository import ProjectMilestoneRepository
from app.db.repositories.site_photo_repository import SitePhotoRepository
from app.db.repositories.site_progress_log_repository import SiteProgressLogRepository


def test_construction_stage_repository() -> None:
    mock_db = MagicMock()
    stage = ConstructionStage(
        id=1, name="Excavation", scope=StageScope.PROJECT.value, sequence_order=1
    )
    repo = ConstructionStageRepository(mock_db)
    mock_db.scalar.return_value = stage
    assert repo.get_by_name("Excavation") is stage
    mock_db.scalars.return_value.all.return_value = [stage]
    assert repo.list_ordered() == [stage]


def test_project_milestone_repository() -> None:
    mock_db = MagicMock()
    milestone = ProjectMilestone(
        id=5,
        project_id=1,
        floor_id=None,
        stage_id=1,
        stage_name="Excavation",
        scope=StageScope.PROJECT.value,
        sequence_order=1,
        completion_percentage=0,
        status=MilestoneStatus.NOT_STARTED.value,
    )
    repo = ProjectMilestoneRepository(mock_db)
    mock_db.scalars.return_value.all.return_value = [milestone]
    assert repo.list_for_project(1) == [milestone]
    mock_db.scalar.return_value = milestone
    assert repo.find_existing(1, None, 1) is milestone
    assert repo.create_many([milestone]) == [milestone]


def test_site_progress_log_and_photo_repositories() -> None:
    mock_db = MagicMock()
    log = SiteProgressLog(
        id=9,
        project_id=1,
        milestone_id=5,
        logged_by_user_id=2,
        log_date=date.today(),
        completion_percentage=50,
    )
    log_repo = SiteProgressLogRepository(mock_db)
    mock_db.scalars.return_value.all.return_value = [log]
    assert log_repo.list_for_project(1) == [log]
    mock_db.scalar.return_value = log
    assert log_repo.get_with_relations(9) is log

    photo = SitePhoto(
        id=3,
        progress_log_id=9,
        project_id=1,
        milestone_id=5,
        uploaded_by_user_id=2,
        storage_key="site_photos/abc.jpg",
        original_filename="slab.jpg",
        content_type="image/jpeg",
        captured_at=datetime.now(timezone.utc),
    )
    photo_repo = SitePhotoRepository(mock_db)
    mock_db.scalars.return_value.all.return_value = [photo]
    assert photo_repo.list_recent_for_project(1) == [photo]

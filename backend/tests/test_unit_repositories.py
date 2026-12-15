from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from app.db.models.unit import Unit, UnitStatus
from app.db.repositories.unit_repository import UnitRepository


def test_unit_repository_queries_and_expired_hold_release() -> None:
    mock_db = MagicMock()
    expired_unit = Unit(
        id=10,
        project_id=1,
        floor_id=3,
        unit_number="201",
        unit_type="3_bhk",
        carpet_area_sqft=1200.0,
        super_built_up_area_sqft=1550.0,
        status=UnitStatus.ON_HOLD.value,
        hold_prospect_name="Expired Prospect",
        hold_expires_at=datetime.now(timezone.utc) - timedelta(hours=2),
    )
    mock_db.scalar.side_effect = [expired_unit, expired_unit, expired_unit]
    mock_db.scalars.return_value.all.side_effect = [[expired_unit], [expired_unit]]

    repo = UnitRepository(mock_db)

    assert repo.get_with_relations(10) is not None
    assert repo.get_for_update(10) is not None
    assert repo.get_by_project_and_number(1, "201") is not None
    assert len(repo.list_for_project(1, status="available", unit_type="3_bhk", facing="East")) == 1

    released = repo.release_expired_holds(project_id=1)
    assert released == 1
    assert expired_unit.status == UnitStatus.AVAILABLE.value
    assert expired_unit.hold_prospect_name is None
    assert expired_unit.hold_expires_at is None
    mock_db.commit.assert_called_once()

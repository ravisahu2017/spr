from unittest.mock import MagicMock

from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.project import Project, ProjectStatus
from app.db.repositories.building_floor_repository import BuildingFloorRepository
from app.db.repositories.project_repository import ProjectRepository


def test_project_repository_queries() -> None:
    mock_db = MagicMock()
    project = Project(
        id=1,
        name="SPR Imperial Heights",
        code="SPR-IH",
        plot_address="Indirapuram, Ghaziabad",
        total_plot_area_sqft=18500.0,
        total_floors=5,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
    )
    mock_db.scalar.return_value = project
    repo = ProjectRepository(mock_db)

    assert repo.get_by_code("SPR-IH") is project
    assert repo.get_by_name("SPR Imperial Heights") is project
    assert repo.get_with_floors(1) is project

    mock_db.scalars.return_value.all.return_value = [project]
    assert repo.list_projects(project_ids=[1]) == [project]


def test_building_floor_repository_queries_and_bulk_insert() -> None:
    mock_db = MagicMock()
    floor = BuildingFloor(
        id=10,
        project_id=1,
        name="Ground Floor Shops",
        floor_type=FloorType.GROUND_SHOPS.value,
        floor_number=0,
        sort_order=1,
        total_units_planned=6,
    )
    repo = BuildingFloorRepository(mock_db)

    mock_db.scalars.return_value.all.return_value = [floor]
    assert repo.list_for_project(1) == [floor]

    mock_db.scalar.return_value = floor
    assert repo.get_by_project_and_name(1, "Ground Floor Shops") is floor

    created = repo.create_many([floor])
    assert created == [floor]
    mock_db.add_all.assert_called_once_with([floor])
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once_with(floor)

"""Idempotent master data seeding CLI (`python -m app.db.seed`)."""

from sqlalchemy.orm import Session

from app.db.models.project import Project
from app.db.repositories.building_floor_repository import BuildingFloorRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.seed_data import (
    SAMPLE_GHAZIABAD_PROJECTS,
    SAMPLE_VENDORS_CONTRACTORS,
    STANDARD_CONSTRUCTION_STAGES,
    STANDARD_MATERIALS_CATALOG,
)
from app.db.session import SessionLocal
from app.services.auth_service import AuthService
from app.services.project_service import build_standard_floors


def seed_master_data(db: Session) -> dict[str, int]:
    """Idempotently seed staff users and Ghaziabad sample projects + floor hierarchies."""
    AuthService(db).seed_default_dev_users()

    project_repo = ProjectRepository(db)
    floor_repo = BuildingFloorRepository(db)

    projects_created = 0
    floors_created = 0

    for item in SAMPLE_GHAZIABAD_PROJECTS:
        existing = project_repo.get_by_code(str(item["code"]))
        if existing:
            continue

        project = project_repo.create(
            Project(
                name=str(item["name"]),
                code=str(item["code"]),
                plot_address=str(item["plot_address"]),
                total_plot_area_sqft=float(item["total_plot_area_sqft"]),
                total_floors=int(item["total_floors"]),
                start_date=item["start_date"],
                target_completion_date=item["target_completion_date"],
                status=item["status"].value,
                description=str(item["description"]),
            )
        )
        projects_created += 1

        floors = build_standard_floors(
            project_id=project.id,
            total_floors=int(item["total_floors"]),
            include_stilt_basement=bool(item["include_stilt_basement"]),
            include_ground_shops=bool(item["include_ground_shops"]),
            default_units_per_floor=int(item["default_units_per_floor"]),
        )
        floor_repo.create_many(floors)
        floors_created += len(floors)

    return {
        "projects_created": projects_created,
        "floors_created": floors_created,
        "stages_catalog_count": len(STANDARD_CONSTRUCTION_STAGES),
        "materials_catalog_count": len(STANDARD_MATERIALS_CATALOG),
        "vendors_catalog_count": len(SAMPLE_VENDORS_CONTRACTORS),
    }


def main() -> None:
    db = SessionLocal()
    try:
        summary = seed_master_data(db)
        print(f"Seed complete: {summary}")
    finally:
        db.close()


if __name__ == "__main__":
    main()

"""Idempotent master data seeding CLI (`python -m app.db.seed`)."""

from datetime import date
from sqlalchemy.orm import Session

from app.db.models.project import Project, ProjectStatus
from app.db.repositories.building_floor_repository import BuildingFloorRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.site_progress_log_repository import SiteProgressLogRepository
from app.db.repositories.user_repository import UserRepository
from app.db.seed_data import (
    SAMPLE_GHAZIABAD_PROJECTS,
    SAMPLE_VENDORS_CONTRACTORS,
    STANDARD_CONSTRUCTION_STAGES,
    STANDARD_MATERIALS_CATALOG,
)
from app.db.session import SessionLocal
from app.models.construction import SiteProgressLogCreateRequest
from app.services.auth_service import AuthService
from app.services.construction_service import ConstructionService
from app.services.project_service import build_standard_floors


def _seed_sample_construction_progress(
    db: Session,
    construction_service: ConstructionService,
    project: Project,
) -> int:
    """Populate initial realistic milestone progress if a project has no logs yet."""
    log_repo = SiteProgressLogRepository(db)
    if log_repo.list_for_project(project.id, limit=1):
        return 0

    user_repo = UserRepository(db)
    engineer = user_repo.get_by_phone("9999000002")
    owner = user_repo.get_by_phone("9999000001")
    if not engineer or not owner:
        return 0

    milestones = construction_service.initialize_project_milestones(project.id)
    logs_created = 0

    if project.code == "SPR-IH":
        targets = {
            ("Excavation", None): (100, True, "Site cleared & excavation completed"),
            ("Foundation / Footing", None): (100, True, "RCC footing cured"),
            ("Plinth Beam", None): (100, True, "Plinth beam casting verified"),
            ("Column & Beam Casting", 1): (100, True, "1st floor columns shuttering stripped"),
            ("Slab Casting", 1): (100, False, "1st floor slab casting completed"),
            ("Column & Beam Casting", 2): (65, False, "2nd floor column reinforcement underway"),
        }
        for m in milestones:
            floor_num = m.floor.floor_number if m.floor else None
            key = (m.stage_name, floor_num)
            if key in targets:
                pct, verify, note = targets[key]
                construction_service.log_progress(
                    project.id,
                    SiteProgressLogCreateRequest(
                        milestone_id=m.id,
                        log_date=date.today(),
                        completion_percentage=pct,
                        masons_count=12,
                        helpers_count=18,
                        electricians_count=2,
                        plumbers_count=2,
                        notes=note,
                    ),
                    engineer,
                )
                logs_created += 1
                if verify:
                    construction_service.verify_milestone(project.id, m.id, owner)
    elif project.status == ProjectStatus.COMPLETED.value:
        for m in milestones[:4]:
            construction_service.log_progress(
                project.id,
                SiteProgressLogCreateRequest(
                    milestone_id=m.id,
                    log_date=date.today(),
                    completion_percentage=100,
                    masons_count=6,
                    helpers_count=8,
                    notes="Completed prior to project handover",
                ),
                engineer,
            )
            construction_service.verify_milestone(project.id, m.id, owner)
            logs_created += 1

    return logs_created


def seed_master_data(db: Session) -> dict[str, int]:
    """Idempotently seed staff users, Ghaziabad projects, floors, stages, and sample logs."""
    AuthService(db).seed_default_dev_users()

    project_repo = ProjectRepository(db)
    floor_repo = BuildingFloorRepository(db)
    construction_service = ConstructionService(db)
    stages = construction_service.ensure_default_stages()

    projects_created = 0
    floors_created = 0
    milestones_created = 0
    sample_logs_created = 0

    for item in SAMPLE_GHAZIABAD_PROJECTS:
        project = project_repo.get_by_code(str(item["code"]))
        if not project:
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

        existing_milestones = construction_service.milestones.list_for_project(project.id)
        if not existing_milestones:
            created_m = construction_service.initialize_project_milestones(project.id)
            milestones_created += len(created_m)

        sample_logs_created += _seed_sample_construction_progress(
            db, construction_service, project
        )

    return {
        "projects_created": projects_created,
        "floors_created": floors_created,
        "milestones_created": milestones_created,
        "sample_logs_created": sample_logs_created,
        "stages_catalog_count": len(stages) or len(STANDARD_CONSTRUCTION_STAGES),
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

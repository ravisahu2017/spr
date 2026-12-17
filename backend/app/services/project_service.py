from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.project import Project, ProjectStatus
from app.db.models.user import User, UserRole
from app.db.repositories.building_floor_repository import BuildingFloorRepository
from app.db.repositories.project_repository import ProjectRepository
from app.models.project import (
    BuildingFloorCreateRequest,
    BuildingFloorResponse,
    BuildingFloorUpdateRequest,
    ProjectCreateRequest,
    ProjectDetailResponse,
    ProjectSummaryResponse,
    ProjectUpdateRequest,
)
from app.services.rbac_service import RBACService


def _ordinal_floor_name(number: int) -> str:
    if 10 <= (number % 100) <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix} Floor"


def build_standard_floors(
    project_id: int,
    total_floors: int,
    include_stilt_basement: bool = True,
    include_ground_shops: bool = True,
    default_units_per_floor: int = 4,
) -> list[BuildingFloor]:
    """Build standard physical floor hierarchy rows for a new project."""
    floors: list[BuildingFloor] = []
    sort_idx = 0

    if include_stilt_basement:
        floors.append(
            BuildingFloor(
                project_id=project_id,
                name="Stilt / Basement",
                floor_type=FloorType.STILT_BASEMENT.value,
                floor_number=-1,
                sort_order=sort_idx,
                total_units_planned=0,
                notes="Parking & foundation services",
            )
        )
        sort_idx += 1

    if include_ground_shops:
        floors.append(
            BuildingFloor(
                project_id=project_id,
                name="Ground Floor Shops",
                floor_type=FloorType.GROUND_SHOPS.value,
                floor_number=0,
                sort_order=sort_idx,
                total_units_planned=default_units_per_floor,
                notes="Commercial shop frontage",
            )
        )
        sort_idx += 1

    for floor_num in range(1, total_floors + 1):
        floors.append(
            BuildingFloor(
                project_id=project_id,
                name=_ordinal_floor_name(floor_num),
                floor_type=FloorType.RESIDENTIAL_FLOOR.value,
                floor_number=floor_num,
                sort_order=sort_idx,
                total_units_planned=default_units_per_floor,
                notes=None,
            )
        )
        sort_idx += 1

    return floors


def to_floor_response(floor: BuildingFloor) -> BuildingFloorResponse:
    return BuildingFloorResponse(
        id=floor.id,
        project_id=floor.project_id,
        name=floor.name,
        floor_type=FloorType(floor.floor_type),
        floor_number=floor.floor_number,
        sort_order=floor.sort_order,
        total_units_planned=floor.total_units_planned,
        notes=floor.notes,
        created_at=floor.created_at,
    )


def to_project_summary(project: Project) -> ProjectSummaryResponse:
    return ProjectSummaryResponse(
        id=project.id,
        name=project.name,
        code=project.code,
        plot_address=project.plot_address,
        total_plot_area_sqft=project.total_plot_area_sqft,
        total_floors=project.total_floors,
        start_date=project.start_date,
        target_completion_date=project.target_completion_date,
        status=ProjectStatus(project.status),
        description=project.description,
        floor_count=len(project.floors) if project.floors is not None else 0,
        created_at=project.created_at,
    )


def to_project_detail(project: Project) -> ProjectDetailResponse:
    summary = to_project_summary(project)
    ordered_floors = sorted(
        project.floors or [], key=lambda f: (f.sort_order, f.id)
    )
    return ProjectDetailResponse(
        **summary.model_dump(),
        floors=[to_floor_response(floor) for floor in ordered_floors],
    )


class ProjectService:
    """Business logic for multi-project setup and physical floor hierarchies."""

    def __init__(self, db: Session) -> None:
        self.projects = ProjectRepository(db)
        self.floors = BuildingFloorRepository(db)

    @staticmethod
    def _ensure_project_access(user: User, project_id: int) -> None:
        role = UserRole(user.role)
        if role == UserRole.PROJECT_OWNER:
            assigned = list(user.assigned_project_ids or [])
            if project_id not in assigned:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not assigned as Project Owner for this project.",
                )
            return
        if (
            role == UserRole.SITE_ENGINEER
            and user.assigned_project_ids
            and project_id not in user.assigned_project_ids
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not assigned to this project.",
            )

    def list_projects(
        self, user: User, skip: int = 0, limit: int = 100
    ) -> list[Project]:
        role = UserRole(user.role)
        project_ids = None
        if role == UserRole.PROJECT_OWNER:
            assigned = list(user.assigned_project_ids or [])
            if not assigned:
                return []
            project_ids = assigned
        elif role == UserRole.SITE_ENGINEER and user.assigned_project_ids:
            project_ids = user.assigned_project_ids
        return self.projects.list_projects(
            project_ids=project_ids, skip=skip, limit=limit
        )

    def get_project(self, project_id: int, user: User) -> Project:
        self._ensure_project_access(user, project_id)
        project = self.projects.get_with_floors(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )
        return project

    def create_project(self, payload: ProjectCreateRequest, user: User) -> Project:
        RBACService.require_roles(user, (UserRole.OWNER,))
        code = payload.code.strip().upper()
        name = payload.name.strip()

        if self.projects.get_by_code(code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Project code '{code}' already exists.",
            )
        if self.projects.get_by_name(name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Project name '{name}' already exists.",
            )

        project = self.projects.create(
            Project(
                name=name,
                code=code,
                plot_address=payload.plot_address.strip(),
                total_plot_area_sqft=payload.total_plot_area_sqft,
                total_floors=payload.total_floors,
                start_date=payload.start_date,
                target_completion_date=payload.target_completion_date,
                status=payload.status.value,
                description=payload.description.strip() if payload.description else None,
            )
        )

        if payload.auto_generate_floors:
            generated = build_standard_floors(
                project_id=project.id,
                total_floors=payload.total_floors,
                include_stilt_basement=payload.include_stilt_basement,
                include_ground_shops=payload.include_ground_shops,
                default_units_per_floor=payload.default_units_per_floor,
            )
            self.floors.create_many(generated)

        return self.projects.get_with_floors(project.id) or project

    def update_project(
        self, project_id: int, payload: ProjectUpdateRequest, user: User
    ) -> Project:
        RBACService.require_roles(user, (UserRole.OWNER,))
        project = self.projects.get_with_floors(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        updates: dict[str, object] = {}
        if payload.name is not None:
            new_name = payload.name.strip()
            existing = self.projects.get_by_name(new_name)
            if existing and existing.id != project_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Project name '{new_name}' already exists.",
                )
            updates["name"] = new_name
        if payload.plot_address is not None:
            updates["plot_address"] = payload.plot_address.strip()
        if payload.total_plot_area_sqft is not None:
            updates["total_plot_area_sqft"] = payload.total_plot_area_sqft
        if payload.total_floors is not None:
            updates["total_floors"] = payload.total_floors
        if payload.start_date is not None:
            updates["start_date"] = payload.start_date
        if payload.target_completion_date is not None:
            updates["target_completion_date"] = payload.target_completion_date
        if payload.status is not None:
            updates["status"] = payload.status.value
        if payload.description is not None:
            updates["description"] = payload.description.strip() or None

        self.projects.update(project, updates)
        return self.projects.get_with_floors(project_id) or project

    def add_floor(
        self, project_id: int, payload: BuildingFloorCreateRequest, user: User
    ) -> BuildingFloor:
        RBACService.require_roles(user, (UserRole.OWNER,))
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        name = payload.name.strip()
        if self.floors.get_by_project_and_name(project_id, name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Floor '{name}' already exists in this project.",
            )

        return self.floors.create(
            BuildingFloor(
                project_id=project_id,
                name=name,
                floor_type=payload.floor_type.value,
                floor_number=payload.floor_number,
                sort_order=payload.sort_order,
                total_units_planned=payload.total_units_planned,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )

    def update_floor(
        self,
        project_id: int,
        floor_id: int,
        payload: BuildingFloorUpdateRequest,
        user: User,
    ) -> BuildingFloor:
        RBACService.require_roles(user, (UserRole.OWNER,))
        floor = self.floors.get(floor_id)
        if not floor or floor.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Building floor not found.",
            )

        updates: dict[str, object] = {}
        if payload.name is not None:
            new_name = payload.name.strip()
            existing = self.floors.get_by_project_and_name(project_id, new_name)
            if existing and existing.id != floor_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Floor '{new_name}' already exists in this project.",
                )
            updates["name"] = new_name
        if payload.floor_type is not None:
            updates["floor_type"] = payload.floor_type.value
        if payload.floor_number is not None:
            updates["floor_number"] = payload.floor_number
        if payload.sort_order is not None:
            updates["sort_order"] = payload.sort_order
        if payload.total_units_planned is not None:
            updates["total_units_planned"] = payload.total_units_planned
        if payload.notes is not None:
            updates["notes"] = payload.notes.strip() or None

        return self.floors.update(floor, updates)

    def delete_floor(self, project_id: int, floor_id: int, user: User) -> None:
        RBACService.require_roles(user, (UserRole.OWNER,))
        floor = self.floors.get(floor_id)
        if not floor or floor.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Building floor not found.",
            )
        self.floors.delete(floor)

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.project import (
    BuildingFloorCreateRequest,
    BuildingFloorResponse,
    BuildingFloorUpdateRequest,
    ProjectCreateRequest,
    ProjectDetailResponse,
    ProjectSummaryResponse,
    ProjectUpdateRequest,
)
from app.services.project_service import (
    ProjectService,
    to_floor_response,
    to_project_detail,
    to_project_summary,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectSummaryResponse])
def list_projects(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectSummaryResponse]:
    """List projects accessible to the authenticated staff user."""
    projects = ProjectService(db).list_projects(current_user, skip=skip, limit=limit)
    return [to_project_summary(project) for project in projects]


@router.post("", response_model=ProjectDetailResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectDetailResponse:
    """Create a project and optionally auto-generate its floor hierarchy (Owner only)."""
    project = ProjectService(db).create_project(payload, current_user)
    return to_project_detail(project)


@router.get("/{project_id}", response_model=ProjectDetailResponse)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectDetailResponse:
    """Fetch full project details with ordered building floor hierarchy."""
    project = ProjectService(db).get_project(project_id, current_user)
    return to_project_detail(project)


@router.patch("/{project_id}", response_model=ProjectDetailResponse)
def update_project(
    project_id: int,
    payload: ProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectDetailResponse:
    """Update project master metadata (Owner only)."""
    project = ProjectService(db).update_project(project_id, payload, current_user)
    return to_project_detail(project)


@router.post(
    "/{project_id}/floors",
    response_model=BuildingFloorResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_floor(
    project_id: int,
    payload: BuildingFloorCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BuildingFloorResponse:
    """Add a physical floor level to a project (Owner only)."""
    floor = ProjectService(db).add_floor(project_id, payload, current_user)
    return to_floor_response(floor)


@router.patch("/{project_id}/floors/{floor_id}", response_model=BuildingFloorResponse)
def update_floor(
    project_id: int,
    floor_id: int,
    payload: BuildingFloorUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BuildingFloorResponse:
    """Update a floor level inside a project (Owner only)."""
    floor = ProjectService(db).update_floor(project_id, floor_id, payload, current_user)
    return to_floor_response(floor)


@router.delete(
    "/{project_id}/floors/{floor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_floor(
    project_id: int,
    floor_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Remove a floor level from a project (Owner only)."""
    ProjectService(db).delete_floor(project_id, floor_id, current_user)

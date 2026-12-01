from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.construction import (
    ConstructionStageResponse,
    ProjectConstructionBoardResponse,
    ProjectMilestoneResponse,
    SitePhotoResponse,
    SiteProgressLogCreateRequest,
    SiteProgressLogResponse,
)
from app.services.construction_service import (
    ConstructionService,
    to_milestone_response,
    to_photo_response,
    to_progress_log_response,
    to_stage_response,
)
from app.services.storage_service import StorageService, get_storage_service

router = APIRouter(prefix="/construction", tags=["construction"])


@router.get("/stages", response_model=list[ConstructionStageResponse])
def list_stages(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConstructionStageResponse]:
    """List standardized project-level and floor-wise construction stages."""
    stages = ConstructionService(db).list_stages()
    return [to_stage_response(stage) for stage in stages]


@router.get(
    "/projects/{project_id}",
    response_model=ProjectConstructionBoardResponse,
)
def get_project_construction_board(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectConstructionBoardResponse:
    """Fetch milestone progress and recent site logs for a project."""
    return ConstructionService(db).get_project_board(project_id, current_user)


@router.post(
    "/projects/{project_id}/initialize",
    response_model=list[ProjectMilestoneResponse],
)
def initialize_project_milestones(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectMilestoneResponse]:
    """Ensure all standardized project and floor-wise milestones exist for a project."""
    service = ConstructionService(db)
    service.get_project_board(project_id, current_user)
    milestones = service.initialize_project_milestones(project_id)
    return [to_milestone_response(m) for m in milestones]


@router.post(
    "/projects/{project_id}/logs",
    response_model=SiteProgressLogResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_site_progress_log(
    project_id: int,
    payload: SiteProgressLogCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SiteProgressLogResponse:
    """Record a daily Site Engineer progress & labor headcount log."""
    log = ConstructionService(db).log_progress(project_id, payload, current_user)
    return to_progress_log_response(log)


@router.post(
    "/projects/{project_id}/milestones/{milestone_id}/verify",
    response_model=ProjectMilestoneResponse,
)
def verify_milestone(
    project_id: int,
    milestone_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectMilestoneResponse:
    """Verify a 100% completed milestone (Owner / Super Admin only)."""
    milestone = ConstructionService(db).verify_milestone(
        project_id, milestone_id, current_user
    )
    return to_milestone_response(milestone)


@router.post(
    "/logs/{log_id}/photos",
    response_model=SitePhotoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_log_photo(
    log_id: int,
    file: UploadFile = File(...),
    caption: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> SitePhotoResponse:
    """Upload a timestamped site photo attached to a progress log."""
    data = await file.read()
    photo = ConstructionService(db).upload_log_photo(
        log_id=log_id,
        filename=file.filename or "site_photo.jpg",
        content_type=file.content_type or "application/octet-stream",
        data=data,
        caption=caption,
        user=current_user,
        storage=storage,
    )
    return to_photo_response(photo)


@router.get("/photos/{photo_id}")
def download_site_photo(
    photo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> Response:
    """Serve an authenticated site progress photo from storage."""
    photo, content = ConstructionService(db).get_photo_bytes(
        photo_id, current_user, storage
    )
    return Response(
        content=content,
        media_type=photo.content_type,
        headers={"Cache-Control": "private, max-age=300"},
    )

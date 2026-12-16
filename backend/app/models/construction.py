from datetime import date, datetime
from pydantic import BaseModel, Field

from app.db.models.construction_stage import StageScope
from app.db.models.project_milestone import MilestoneStatus


class ConstructionStageCreateRequest(BaseModel):
    """Owner payload to add a standardized construction stage."""

    name: str = Field(min_length=2, max_length=120)
    scope: StageScope
    sequence_order: int = Field(default=100, ge=1, le=1000)


class ConstructionStageUpdateRequest(BaseModel):
    """Owner payload to edit, reorder, or deactivate a construction stage."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    scope: StageScope | None = None
    sequence_order: int | None = Field(default=None, ge=1, le=1000)
    is_active: bool | None = None


class ConstructionStageResponse(BaseModel):
    """Standardized construction stage definition."""

    id: int
    name: str
    scope: StageScope
    sequence_order: int
    is_default: bool
    is_active: bool = True


class ProjectMilestoneResponse(BaseModel):
    """Tracked project-level or floor-wise construction milestone."""

    id: int
    project_id: int
    floor_id: int | None = None
    floor_name: str | None = None
    floor_number: int | None = None
    stage_id: int
    stage_name: str
    scope: StageScope
    sequence_order: int
    completion_percentage: int
    status: MilestoneStatus
    completed_at: datetime | None = None
    is_verified: bool
    verified_by_user_id: int | None = None
    verified_at: datetime | None = None


class SitePhotoResponse(BaseModel):
    """Timestamped construction site photo metadata."""

    id: int
    progress_log_id: int
    project_id: int
    milestone_id: int
    original_filename: str
    content_type: str
    caption: str | None = None
    captured_at: datetime
    image_url: str


class SiteProgressLogCreateRequest(BaseModel):
    """Daily Site Engineer progress & labor headcount submission."""

    milestone_id: int
    log_date: date
    completion_percentage: int = Field(ge=0, le=100)
    masons_count: int = Field(default=0, ge=0, le=500)
    helpers_count: int = Field(default=0, ge=0, le=500)
    electricians_count: int = Field(default=0, ge=0, le=500)
    plumbers_count: int = Field(default=0, ge=0, le=500)
    notes: str | None = Field(default=None, max_length=2000)


class SiteProgressLogResponse(BaseModel):
    """Serialized immutable daily site progress log."""

    id: int
    project_id: int
    milestone_id: int
    stage_name: str
    floor_name: str | None = None
    logged_by_user_id: int
    logged_by_name: str
    log_date: date
    completion_percentage: int
    masons_count: int
    helpers_count: int
    electricians_count: int
    plumbers_count: int
    notes: str | None = None
    photos: list[SitePhotoResponse] = Field(default_factory=list)
    created_at: datetime


class ProjectConstructionBoardResponse(BaseModel):
    """Aggregated construction milestone & recent log view for a project."""

    project_id: int
    project_name: str
    project_code: str
    overall_completion_percentage: int
    total_milestones: int
    completed_milestones: int
    in_progress_milestones: int
    milestones: list[ProjectMilestoneResponse] = Field(default_factory=list)
    recent_logs: list[SiteProgressLogResponse] = Field(default_factory=list)

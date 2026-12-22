from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator

from app.core.validators import validate_optional_min_text, validate_required_text
from app.db.models.building_floor import FloorType
from app.db.models.project import ProjectStatus


class BuildingFloorCreateRequest(BaseModel):
    """Payload to add a floor level to a project."""

    name: str = Field(min_length=2, max_length=80)
    floor_type: FloorType
    floor_number: int = Field(ge=-5, le=100)
    sort_order: int = Field(ge=-10, le=200)
    total_units_planned: int = Field(default=0, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=255)

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        return validate_required_text(value, "Floor name", min_len=2)


class BuildingFloorUpdateRequest(BaseModel):
    """Payload to update an existing floor level."""

    name: str | None = Field(default=None, min_length=2, max_length=80)
    floor_type: FloorType | None = None
    floor_number: int | None = Field(default=None, ge=-5, le=100)
    sort_order: int | None = Field(default=None, ge=-10, le=200)
    total_units_planned: int | None = Field(default=None, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=255)


class BuildingFloorResponse(BaseModel):
    """Serialized building floor record."""

    id: int
    project_id: int
    name: str
    floor_type: FloorType
    floor_number: int
    sort_order: int
    total_units_planned: int
    notes: str | None = None
    created_at: datetime


class ProjectCreateRequest(BaseModel):
    """Payload to create a development project and optionally generate floors."""

    name: str = Field(min_length=2, max_length=150)
    code: str = Field(min_length=2, max_length=32)
    plot_address: str = Field(min_length=2, max_length=500)
    total_plot_area_sqft: float = Field(gt=0)
    total_floors: int = Field(ge=1, le=50)
    start_date: date | None = None
    target_completion_date: date | None = None
    status: ProjectStatus = ProjectStatus.PLANNING
    description: str | None = None
    auto_generate_floors: bool = True
    include_stilt_basement: bool = True
    include_ground_shops: bool = True
    default_units_per_floor: int = Field(default=4, ge=0, le=50)

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        return validate_required_text(value, "Project name", min_len=2)

    @field_validator("code")
    @classmethod
    def _validate_code(cls, value: str) -> str:
        return validate_required_text(value, "Project code", min_len=2)

    @field_validator("plot_address")
    @classmethod
    def _validate_address(cls, value: str) -> str:
        return validate_required_text(value, "Plot address", min_len=2)


class ProjectUpdateRequest(BaseModel):
    """Payload to update project metadata."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    plot_address: str | None = Field(default=None, min_length=2, max_length=500)
    total_plot_area_sqft: float | None = Field(default=None, gt=0)
    total_floors: int | None = Field(default=None, ge=1, le=50)
    start_date: date | None = None
    target_completion_date: date | None = None
    status: ProjectStatus | None = None
    description: str | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str | None) -> str | None:
        return validate_optional_min_text(value, "Project name", min_len=2)

    @field_validator("plot_address")
    @classmethod
    def _validate_address(cls, value: str | None) -> str | None:
        return validate_optional_min_text(value, "Plot address", min_len=2)


class ProjectSummaryResponse(BaseModel):
    """Summary project record returned in project lists."""

    id: int
    name: str
    code: str
    plot_address: str
    total_plot_area_sqft: float
    total_floors: int
    start_date: date | None = None
    target_completion_date: date | None = None
    status: ProjectStatus
    description: str | None = None
    floor_count: int
    created_at: datetime


class ProjectDetailResponse(ProjectSummaryResponse):
    """Full project record including ordered floor hierarchy."""

    floors: list[BuildingFloorResponse] = Field(default_factory=list)

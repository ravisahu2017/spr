from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.building_floor import FloorType
from app.db.models.construction_stage import ConstructionStage, StageScope
from app.db.models.project_milestone import MilestoneStatus, ProjectMilestone
from app.db.models.site_photo import SitePhoto
from app.db.models.site_progress_log import SiteProgressLog
from app.db.models.user import User, UserRole
from app.db.repositories.construction_stage_repository import ConstructionStageRepository
from app.db.repositories.project_milestone_repository import ProjectMilestoneRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.site_photo_repository import SitePhotoRepository
from app.db.repositories.site_progress_log_repository import SiteProgressLogRepository
from app.db.seed_data import STANDARD_CONSTRUCTION_STAGES
from app.models.construction import (
    ConstructionStageCreateRequest,
    ConstructionStageResponse,
    ConstructionStageUpdateRequest,
    ProjectConstructionBoardResponse,
    ProjectMilestoneResponse,
    SitePhotoResponse,
    SiteProgressLogCreateRequest,
    SiteProgressLogResponse,
)
from app.services.collection_service import CollectionService
from app.services.notification_service import NotificationService
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService
from app.services.storage_service import StorageService

ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_PHOTO_BYTES = 10 * 1024 * 1024


def to_stage_response(stage: ConstructionStage) -> ConstructionStageResponse:
    return ConstructionStageResponse(
        id=stage.id,
        name=stage.name,
        scope=StageScope(stage.scope),
        sequence_order=stage.sequence_order,
        is_default=stage.is_default,
        is_active=getattr(stage, "is_active", True),
    )


def to_milestone_response(milestone: ProjectMilestone) -> ProjectMilestoneResponse:
    floor = milestone.floor
    return ProjectMilestoneResponse(
        id=milestone.id,
        project_id=milestone.project_id,
        floor_id=milestone.floor_id,
        floor_name=floor.name if floor else None,
        floor_number=floor.floor_number if floor else None,
        stage_id=milestone.stage_id,
        stage_name=milestone.stage_name,
        scope=StageScope(milestone.scope),
        sequence_order=milestone.sequence_order,
        completion_percentage=milestone.completion_percentage,
        status=MilestoneStatus(milestone.status),
        completed_at=milestone.completed_at,
        is_verified=milestone.is_verified,
        verified_by_user_id=milestone.verified_by_user_id,
        verified_at=milestone.verified_at,
    )


def to_photo_response(photo: SitePhoto) -> SitePhotoResponse:
    return SitePhotoResponse(
        id=photo.id,
        progress_log_id=photo.progress_log_id,
        project_id=photo.project_id,
        milestone_id=photo.milestone_id,
        original_filename=photo.original_filename,
        content_type=photo.content_type,
        caption=photo.caption,
        captured_at=photo.captured_at,
        image_url=f"{settings.API_V1_PREFIX}/construction/photos/{photo.id}",
    )


def to_progress_log_response(log: SiteProgressLog) -> SiteProgressLogResponse:
    milestone = log.milestone
    floor_name = milestone.floor.name if milestone and milestone.floor else None
    return SiteProgressLogResponse(
        id=log.id,
        project_id=log.project_id,
        milestone_id=log.milestone_id,
        stage_name=milestone.stage_name if milestone else "",
        floor_name=floor_name,
        logged_by_user_id=log.logged_by_user_id,
        logged_by_name=log.logged_by.full_name if log.logged_by else "Staff",
        log_date=log.log_date,
        completion_percentage=log.completion_percentage,
        masons_count=log.masons_count,
        helpers_count=log.helpers_count,
        electricians_count=log.electricians_count,
        plumbers_count=log.plumbers_count,
        notes=log.notes,
        photos=[to_photo_response(photo) for photo in (log.photos or [])],
        created_at=log.created_at,
    )


def _derive_milestone_status(pct: int) -> MilestoneStatus:
    if pct <= 0:
        return MilestoneStatus.NOT_STARTED
    if pct >= 100:
        return MilestoneStatus.COMPLETED
    return MilestoneStatus.IN_PROGRESS


class ConstructionService:
    """Business logic for standardized construction stages, milestones, logs, and site photos."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.stages = ConstructionStageRepository(db)
        self.milestones = ProjectMilestoneRepository(db)
        self.logs = SiteProgressLogRepository(db)
        self.photos = SitePhotoRepository(db)

    def ensure_default_stages(self) -> list[ConstructionStage]:
        """Idempotently populate standardized construction stages."""
        existing = self.stages.list_ordered(active_only=False)
        if existing:
            return self.stages.list_ordered(active_only=True)

        created: list[ConstructionStage] = []
        for stage_def in STANDARD_CONSTRUCTION_STAGES:
            if not self.stages.get_by_name(str(stage_def["name"])):
                created.append(
                    self.stages.create(
                        ConstructionStage(
                            name=str(stage_def["name"]),
                            scope=str(stage_def["scope"]),
                            sequence_order=int(stage_def["sequence_order"]),
                            is_default=True,
                            is_active=True,
                        )
                    )
                )
        return self.stages.list_ordered(active_only=True)

    def list_stages(
        self, include_inactive: bool = False, user: User | None = None
    ) -> list[ConstructionStage]:
        if include_inactive:
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only Owner can view inactive construction stages.",
                )
            RBACService.require_roles(user, (UserRole.OWNER,))
        stages = self.ensure_default_stages()
        if include_inactive:
            return self.stages.list_ordered(active_only=False)
        return stages

    def create_stage(
        self, payload: ConstructionStageCreateRequest, user: User
    ) -> ConstructionStage:
        RBACService.require_roles(user, (UserRole.OWNER,))
        name = payload.name.strip()
        if self.stages.get_by_name(name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Construction stage '{name}' already exists.",
            )
        return self.stages.create(
            ConstructionStage(
                name=name,
                scope=payload.scope.value,
                sequence_order=payload.sequence_order,
                is_default=False,
                is_active=True,
            )
        )

    def update_stage(
        self, stage_id: int, payload: ConstructionStageUpdateRequest, user: User
    ) -> ConstructionStage:
        RBACService.require_roles(user, (UserRole.OWNER,))
        stage = self.stages.get(stage_id)
        if not stage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Construction stage not found.",
            )
        if payload.is_active is False and stage.is_active:
            active_stages = self.stages.list_ordered(active_only=True)
            if len(active_stages) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot deactivate the last active construction stage.",
                )
        updates: dict[str, object] = {}
        if payload.name is not None:
            cleaned_name = payload.name.strip()
            existing = self.stages.get_by_name(cleaned_name)
            if existing and existing.id != stage.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Construction stage '{cleaned_name}' already exists.",
                )
            updates["name"] = cleaned_name
        if payload.scope is not None:
            updates["scope"] = payload.scope.value
        if payload.sequence_order is not None:
            updates["sequence_order"] = payload.sequence_order
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active
        return self.stages.update(stage, updates)

    def delete_stage(self, stage_id: int, user: User) -> None:
        RBACService.require_roles(user, (UserRole.OWNER,))
        stage = self.stages.get(stage_id)
        if not stage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Construction stage not found.",
            )
        if stage.is_active and len(self.stages.list_ordered(active_only=True)) <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete the last active construction stage.",
            )
        refs = self.stages.count_references(stage)
        if refs > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Construction stage '{stage.name}' is used by {refs} milestone or "
                    "payment plan template row(s). Deactivate it instead of deleting."
                ),
            )
        self.stages.delete(stage)

    def initialize_project_milestones(self, project_id: int) -> list[ProjectMilestone]:
        """Create any missing project-level and floor-wise milestones for a project."""
        project = self.projects.get_with_floors(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        stages = self.ensure_default_stages()
        to_create: list[ProjectMilestone] = []
        ordered_floors = sorted(
            project.floors or [], key=lambda f: (f.sort_order, f.id)
        )

        for stage in stages:
            if stage.scope == StageScope.PROJECT.value:
                if not self.milestones.find_existing(project_id, None, stage.id):
                    to_create.append(
                        ProjectMilestone(
                            project_id=project_id,
                            floor_id=None,
                            stage_id=stage.id,
                            stage_name=stage.name,
                            scope=stage.scope,
                            sequence_order=stage.sequence_order,
                            completion_percentage=0,
                            status=MilestoneStatus.NOT_STARTED.value,
                        )
                    )
            else:
                for floor in ordered_floors:
                    if floor.floor_type == FloorType.TERRACE.value:
                        continue
                    if not self.milestones.find_existing(project_id, floor.id, stage.id):
                        to_create.append(
                            ProjectMilestone(
                                project_id=project_id,
                                floor_id=floor.id,
                                stage_id=stage.id,
                                stage_name=stage.name,
                                scope=stage.scope,
                                sequence_order=(floor.sort_order + 1) * 100
                                + stage.sequence_order,
                                completion_percentage=0,
                                status=MilestoneStatus.NOT_STARTED.value,
                            )
                        )

        if to_create:
            self.milestones.create_many(to_create)

        return self.milestones.list_for_project(project_id)

    def get_project_board(
        self, project_id: int, user: User
    ) -> ProjectConstructionBoardResponse:
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get_with_floors(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        milestones = self.milestones.list_for_project(project_id)
        if not milestones:
            milestones = self.initialize_project_milestones(project_id)

        total = len(milestones)
        completed = sum(1 for m in milestones if m.completion_percentage >= 100)
        in_progress = sum(
            1 for m in milestones if 0 < m.completion_percentage < 100
        )
        overall_pct = (
            round(sum(m.completion_percentage for m in milestones) / total)
            if total > 0
            else 0
        )
        recent_logs = self.logs.list_for_project(project_id, limit=30)

        return ProjectConstructionBoardResponse(
            project_id=project.id,
            project_name=project.name,
            project_code=project.code,
            overall_completion_percentage=overall_pct,
            total_milestones=total,
            completed_milestones=completed,
            in_progress_milestones=in_progress,
            milestones=[to_milestone_response(m) for m in milestones],
            recent_logs=[to_progress_log_response(log) for log in recent_logs],
        )

    def log_progress(
        self,
        project_id: int,
        payload: SiteProgressLogCreateRequest,
        user: User,
    ) -> SiteProgressLog:
        RBACService.require_capability(user, "can_log_site_progress")
        ProjectService._ensure_project_access(user, project_id)

        milestone = self.milestones.get_with_floor(payload.milestone_id)
        if not milestone or milestone.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Milestone not found for this project.",
            )

        if milestone.is_verified and UserRole(user.role) not in {
            UserRole.OWNER,
            UserRole.PROJECT_OWNER,
        }:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Verified milestones cannot be altered without Owner approval.",
            )

        new_status = _derive_milestone_status(payload.completion_percentage)
        now = datetime.now(timezone.utc)
        milestone_updates: dict[str, object] = {
            "completion_percentage": payload.completion_percentage,
            "status": new_status.value,
            "completed_at": now if new_status == MilestoneStatus.COMPLETED else None,
        }
        if payload.completion_percentage < 100 and milestone.is_verified:
            milestone_updates["is_verified"] = False
            milestone_updates["verified_by_user_id"] = None
            milestone_updates["verified_at"] = None

        self.milestones.update(milestone, milestone_updates)

        created_log = self.logs.create(
            SiteProgressLog(
                project_id=project_id,
                milestone_id=milestone.id,
                logged_by_user_id=user.id,
                log_date=payload.log_date,
                completion_percentage=payload.completion_percentage,
                masons_count=payload.masons_count,
                helpers_count=payload.helpers_count,
                electricians_count=payload.electricians_count,
                plumbers_count=payload.plumbers_count,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )
        if payload.completion_percentage >= 100 and isinstance(self.db, Session):
            project = self.projects.get(project_id)
            label = (
                f"{milestone.floor.name} · {milestone.stage_name}"
                if milestone.floor
                else milestone.stage_name
            )
            NotificationService(self.db).dispatch_to_rule_targets_non_blocking(
                event_key="milestone_100_verify",
                project_id=project_id,
                context={
                    "project_name": project.name if project else f"Project #{project_id}",
                    "milestone_label": label,
                },
                reference_type="project_milestone",
                reference_id=milestone.id,
                user=user,
            )
        return self.logs.get_with_relations(created_log.id) or created_log

    def verify_milestone(
        self, project_id: int, milestone_id: int, user: User
    ) -> ProjectMilestone:
        RBACService.require_capability(user, "can_modify_verified_site_logs")
        ProjectService._ensure_project_access(user, project_id)
        milestone = self.milestones.get_with_floor(milestone_id)
        if not milestone or milestone.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Milestone not found for this project.",
            )
        if milestone.completion_percentage < 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Milestone must be 100% complete before verification.",
            )

        updated = self.milestones.update(
            milestone,
            {
                "is_verified": True,
                "verified_by_user_id": user.id,
                "verified_at": datetime.now(timezone.utc),
            },
        )
        CollectionService(self.db).trigger_demands_for_milestone(updated, actor=user)
        return updated

    def upload_log_photo(
        self,
        log_id: int,
        filename: str,
        content_type: str,
        data: bytes,
        caption: str | None,
        user: User,
        storage: StorageService,
    ) -> SitePhoto:
        RBACService.require_capability(user, "can_log_site_progress")
        log = self.logs.get_with_relations(log_id)
        if not log:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Progress log not found.",
            )
        ProjectService._ensure_project_access(user, log.project_id)

        if content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported image format. Upload JPEG, PNG, or WebP.",
            )
        if not data or len(data) > MAX_PHOTO_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Photo size must be between 1 byte and 10 MB.",
            )

        storage_key = storage.save_bytes(
            f"site_photos_p{log.project_id}", filename or "site.jpg", data
        )
        return self.photos.create(
            SitePhoto(
                progress_log_id=log.id,
                project_id=log.project_id,
                milestone_id=log.milestone_id,
                uploaded_by_user_id=user.id,
                storage_key=storage_key,
                original_filename=filename or "site.jpg",
                content_type=content_type,
                caption=caption.strip() if caption else None,
                captured_at=datetime.now(timezone.utc),
            )
        )

    def get_photo_bytes(
        self, photo_id: int, user: User, storage: StorageService
    ) -> tuple[SitePhoto, bytes]:
        photo = self.photos.get(photo_id)
        if not photo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Site photo not found.",
            )
        ProjectService._ensure_project_access(user, photo.project_id)
        try:
            content = storage.read_bytes(photo.storage_key)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Photo file missing from storage.",
            ) from exc
        return photo, content

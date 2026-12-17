from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.notification_log import NotificationDeliveryStatus
from app.db.models.notification_rule import (
    NotificationCategory,
    NotificationChannelMode,
)
from app.db.models.user import User
from app.db.session import get_db
from app.models.notification import (
    InternalRecipientGroup,
    NotificationDispatchRequest,
    NotificationDispatchResponse,
    NotificationHubBoardResponse,
    NotificationLogResponse,
    NotificationResendRequest,
    NotificationRuleResponse,
    NotificationRuleUpdateRequest,
)
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/board", response_model=NotificationHubBoardResponse)
def get_notification_hub_board(
    project_id: int | None = Query(default=None),
    category: NotificationCategory | None = Query(default=None),
    channel_mode: NotificationChannelMode | None = Query(default=None),
    status_filter: NotificationDeliveryStatus | None = Query(
        default=None, alias="status"
    ),
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationHubBoardResponse:
    """Fetch notification hub KPIs, audit logs, and rules (Owner / Accounts & Sales)."""
    return NotificationService(db).get_hub_board(
        current_user,
        project_id=project_id,
        category=category,
        channel_mode=channel_mode,
        status_filter=status_filter,
        search=search,
    )


@router.get("/rules", response_model=list[NotificationRuleResponse])
def list_notification_rules(
    category: NotificationCategory | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NotificationRuleResponse]:
    """List Owner-configured event notification rules."""
    return NotificationService(db).list_rules(current_user, category)


@router.get("/internal-recipients", response_model=list[InternalRecipientGroup])
def list_internal_notification_recipients(
    project_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InternalRecipientGroup]:
    """Resolve active internal staff candidates for Owner, Accounts Member, Project Owner (fallback->Owner), and Site Engineer."""
    return NotificationService(db).resolve_internal_recipients(project_id, current_user)


@router.patch("/rules/{rule_id}", response_model=NotificationRuleResponse)
def update_notification_rule(
    rule_id: int,
    payload: NotificationRuleUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationRuleResponse:
    """Update default 3-mode channel, toggle active, or set templates (Owner only)."""
    return NotificationService(db).update_rule(rule_id, payload, current_user)


@router.get("/logs", response_model=list[NotificationLogResponse])
def list_notification_logs(
    project_id: int | None = Query(default=None),
    category: NotificationCategory | None = Query(default=None),
    channel_mode: NotificationChannelMode | None = Query(default=None),
    status_filter: NotificationDeliveryStatus | None = Query(
        default=None, alias="status"
    ),
    search: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=100, ge=1, le=300),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NotificationLogResponse]:
    """List notification delivery audit logs (Site Engineers exclude financial logs)."""
    return NotificationService(db).list_logs(
        current_user,
        project_id=project_id,
        category=category,
        channel_mode=channel_mode,
        status_filter=status_filter,
        search=search,
        limit=limit,
    )


@router.post(
    "/dispatch",
    response_model=NotificationDispatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def dispatch_notification(
    payload: NotificationDispatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationDispatchResponse:
    """Dispatch a 3-mode notification (`spr_whatsapp_with_sms_fallback`, `user_whatsapp`, or `sms`)."""
    return NotificationService(db).dispatch(payload, current_user)


@router.post(
    "/logs/{log_id}/resend",
    response_model=NotificationDispatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def resend_notification_log(
    log_id: int,
    payload: NotificationResendRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationDispatchResponse:
    """Resend a logged notification, optionally overriding its channel mode."""
    return NotificationService(db).resend_log(
        log_id,
        current_user,
        payload.channel_mode if payload else None,
    )

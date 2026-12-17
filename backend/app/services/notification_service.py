import logging
from typing import Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.notification_log import (
    NotificationDeliveryStatus,
    NotificationLog,
)
from app.db.models.notification_rule import (
    NotificationAudience,
    NotificationCategory,
    NotificationChannelMode,
    NotificationRule,
)
from app.db.models.user import User, UserRole
from app.db.notification_seed_data import DEFAULT_NOTIFICATION_RULES
from app.db.repositories.notification_log_repository import NotificationLogRepository
from app.db.repositories.notification_rule_repository import NotificationRuleRepository
from app.db.repositories.user_repository import UserRepository
from app.models.notification import (
    InternalRecipientCandidate,
    InternalRecipientGroup,
    NotificationDispatchRequest,
    NotificationDispatchResponse,
    NotificationHubBoardResponse,
    NotificationLogResponse,
    NotificationRuleResponse,
    NotificationRuleUpdateRequest,
)
from app.services.notification_providers import (
    NotificationGatewayProvider,
    build_whatsapp_deeplink,
    get_default_providers,
    normalize_indian_phone,
    redact_message_for_role,
)
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService

logger = logging.getLogger("spr.notifications")

_ROLE_LABELS: dict[UserRole, str] = {
    UserRole.OWNER: "Owner",
    UserRole.ACCOUNTS_SALES: "Accounts Member",
    UserRole.PROJECT_OWNER: "Project Owner",
    UserRole.SITE_ENGINEER: "Site Engineer",
}


def _default_recipient_roles_for_spec(spec: dict[str, object]) -> list[str]:
    explicit = spec.get("default_recipient_roles")
    if isinstance(explicit, list) and explicit:
        return [str(r) for r in explicit]
    audience = str(spec.get("audience", ""))
    event_key = str(spec.get("event_key", ""))
    if audience not in {NotificationAudience.INTERNAL_TEAM.value, NotificationAudience.MIXED.value}:
        return []
    if event_key in {"milestone_verified", "vendor_bill_reviewed", "contractor_bill_reviewed"}:
        return [UserRole.ACCOUNTS_SALES.value]
    if event_key in {"gate_grn_recorded", "buyer_kyc_missing", "hold_auto_expired"}:
        return [UserRole.ACCOUNTS_SALES.value]
    if event_key in {"milestone_100_verify", "site_progress_logged", "low_stock_alert", "boq_overrun_alert", "grn_flagged"}:
        return [UserRole.PROJECT_OWNER.value]
    return [UserRole.OWNER.value]


class _SafeFormatMap(dict[str, Any]):
    """Keep missing template placeholders readable instead of raising KeyError."""

    def __missing__(self, key: str) -> str:
        return "-"


def to_rule_response(rule: NotificationRule) -> NotificationRuleResponse:
    return NotificationRuleResponse(
        id=rule.id,
        event_key=rule.event_key,
        title=rule.title,
        category=NotificationCategory(rule.category),
        audience=NotificationAudience(rule.audience),
        description=rule.description,
        default_mode=NotificationChannelMode(rule.default_mode),
        is_enabled=rule.is_enabled,
        is_financial=rule.is_financial,
        default_recipient_roles=[
            UserRole(r) for r in (rule.default_recipient_roles or [])
        ],
        whatsapp_template_name=rule.whatsapp_template_name,
        sms_dlt_template_id=rule.sms_dlt_template_id,
        message_template=rule.message_template,
        sort_order=rule.sort_order,
        updated_at=rule.updated_at,
    )


def to_log_response(log: NotificationLog) -> NotificationLogResponse:
    return NotificationLogResponse(
        id=log.id,
        project_id=log.project_id,
        event_key=log.event_key,
        category=NotificationCategory(log.category),
        channel_mode=NotificationChannelMode(log.channel_mode),
        recipient_name=log.recipient_name,
        recipient_phone=log.recipient_phone,
        recipient_role=log.recipient_role,
        message_text=log.message_text,
        whatsapp_url=log.whatsapp_url,
        status=NotificationDeliveryStatus(log.status),
        provider_name=log.provider_name,
        provider_message_id=log.provider_message_id,
        fallback_used=log.fallback_used,
        fallback_reason=log.fallback_reason,
        error_message=log.error_message,
        reference_type=log.reference_type,
        reference_id=log.reference_id,
        is_financial=log.is_financial,
        triggered_by_user_id=log.triggered_by_user_id,
        resent_from_log_id=log.resent_from_log_id,
        created_at=log.created_at,
    )


_CUSTOMER_RECIPIENT_ROLES = {"buyer", "customer", "prospect"}


def _is_customer_target(rule: NotificationRule, recipient_role: str | None) -> bool:
    """Return True when the notification targets a real buyer/prospect customer."""
    if rule.audience == NotificationAudience.BUYER.value:
        return True
    return (recipient_role or "").strip().lower() in _CUSTOMER_RECIPIENT_ROLES


class NotificationService:
    """Central 3-mode WhatsApp & SMS notification engine and audit hub."""

    def __init__(
        self,
        db: Session,
        whatsapp_provider: NotificationGatewayProvider | None = None,
        sms_provider: NotificationGatewayProvider | None = None,
    ) -> None:
        self.db = db
        self.rules = NotificationRuleRepository(db)
        self.logs = NotificationLogRepository(db)
        default_wa, default_sms = get_default_providers()
        self.whatsapp_provider = whatsapp_provider or default_wa
        self.sms_provider = sms_provider or default_sms

    def ensure_default_rules(self) -> int:
        """Idempotently insert missing default event rules."""
        existing_by_key = {
            rule.event_key: rule for rule in self.rules.list_ordered()
        }
        to_create: list[NotificationRule] = []
        for spec in DEFAULT_NOTIFICATION_RULES:
            event_key = str(spec["event_key"])
            default_roles = _default_recipient_roles_for_spec(spec)
            if event_key in existing_by_key:
                existing_rule = existing_by_key[event_key]
                if not (existing_rule.default_recipient_roles or []) and default_roles:
                    self.rules.update(
                        existing_rule, {"default_recipient_roles": default_roles}
                    )
                continue
            to_create.append(
                NotificationRule(
                    event_key=event_key,
                    title=str(spec["title"]),
                    category=str(spec["category"]),
                    audience=str(spec["audience"]),
                    description=str(spec["description"]),
                    default_mode=str(spec["default_mode"]),
                    is_enabled=bool(spec["is_enabled"]),
                    is_financial=bool(spec["is_financial"]),
                    default_recipient_roles=default_roles,
                    whatsapp_template_name=(
                        str(spec["whatsapp_template_name"])
                        if spec.get("whatsapp_template_name")
                        else None
                    ),
                    sms_dlt_template_id=(
                        str(spec["sms_dlt_template_id"])
                        if spec.get("sms_dlt_template_id")
                        else None
                    ),
                    message_template=str(spec["message_template"]),
                    sort_order=int(spec["sort_order"]),  # type: ignore[arg-type]
                )
            )
        if to_create:
            self.rules.create_many(to_create)
        return len(to_create)

    def _get_rule_or_404(self, event_key: str) -> NotificationRule:
        if isinstance(self.db, Session) and self.rules.count_all() == 0:
            self.ensure_default_rules()
        rule = self.rules.get_by_event_key(event_key)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Notification rule '{event_key}' not found.",
            )
        return rule

    def list_rules(
        self, user: User, category: NotificationCategory | None = None
    ) -> list[NotificationRuleResponse]:
        """List event rules (Owner, Project Owner & Accounts & Sales; blocked for Site Engineer)."""
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        if isinstance(self.db, Session):
            self.ensure_default_rules()
        rows = self.rules.list_ordered(category.value if category else None)
        return [to_rule_response(r) for r in rows]

    def resolve_internal_recipients(
        self, project_id: int | None = None, user: User | None = None
    ) -> list[InternalRecipientGroup]:
        """Resolve active staff candidates for Owner, Accounts Member, Project Owner (fallback->Owner), Site Engineer."""
        if user is not None and project_id is not None:
            ProjectService._ensure_project_access(user, project_id)
        all_active = [
            u for u in UserRepository(self.db).list_users(limit=250) if u.is_active
        ]
        owners = [u for u in all_active if u.role == UserRole.OWNER.value]
        accounts = [u for u in all_active if u.role == UserRole.ACCOUNTS_SALES.value]
        project_owners_raw = [
            u for u in all_active if u.role == UserRole.PROJECT_OWNER.value
        ]
        if project_id is not None:
            project_owners = [
                u
                for u in project_owners_raw
                if project_id in (u.assigned_project_ids or [])
            ]
        else:
            project_owners = project_owners_raw

        po_fallback = len(project_owners) == 0
        resolved_project_owners = owners if po_fallback else project_owners

        engineers_raw = [u for u in all_active if u.role == UserRole.SITE_ENGINEER.value]
        if project_id is not None:
            assigned_engs = [
                u
                for u in engineers_raw
                if not u.assigned_project_ids
                or project_id in (u.assigned_project_ids or [])
            ]
            engineers = assigned_engs or engineers_raw
        else:
            engineers = engineers_raw

        def to_group(
            role: UserRole, staff: list[User], fallback: bool = False
        ) -> InternalRecipientGroup:
            return InternalRecipientGroup(
                role=role,
                label=_ROLE_LABELS[role],
                fallback_to_owner=fallback,
                candidates=[
                    InternalRecipientCandidate(
                        user_id=u.id,
                        full_name=u.full_name,
                        phone=u.phone,
                        role=UserRole(u.role),
                        resolved_from_fallback=fallback,
                    )
                    for u in staff
                ],
            )

        return [
            to_group(UserRole.OWNER, owners, False),
            to_group(UserRole.ACCOUNTS_SALES, accounts, False),
            to_group(UserRole.PROJECT_OWNER, resolved_project_owners, po_fallback),
            to_group(UserRole.SITE_ENGINEER, engineers, False),
        ]

    def resolve_target_users_for_role(
        self, target_role: UserRole, project_id: int | None
    ) -> list[User]:
        """Resolve active User records for an internal role (`project_owner` falls back to `owner`)."""
        if not isinstance(self.db, Session):
            return []
        all_active = [
            u for u in UserRepository(self.db).list_users(limit=250) if u.is_active
        ]
        owners = [u for u in all_active if u.role == UserRole.OWNER.value]
        if target_role == UserRole.OWNER:
            return owners
        if target_role == UserRole.PROJECT_OWNER:
            matched = [
                u
                for u in all_active
                if u.role == UserRole.PROJECT_OWNER.value
                and (project_id is None or project_id in (u.assigned_project_ids or []))
            ]
            return matched if matched else owners
        if target_role == UserRole.SITE_ENGINEER:
            matched = [
                u
                for u in all_active
                if u.role == UserRole.SITE_ENGINEER.value
                and (
                    project_id is None
                    or not u.assigned_project_ids
                    or project_id in (u.assigned_project_ids or [])
                )
            ]
            return matched
        return [u for u in all_active if u.role == UserRole.ACCOUNTS_SALES.value]

    def update_rule(
        self, rule_id: int, payload: NotificationRuleUpdateRequest, user: User
    ) -> NotificationRuleResponse:
        """Update default 3-mode channel, target roles, enable flag, or templates (Owner only)."""
        RBACService.require_roles(user, (UserRole.OWNER,))
        rule = self.rules.get(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification rule not found.",
            )
        effective_mode = (
            payload.default_mode.value
            if payload.default_mode is not None
            else rule.default_mode
        )
        if (
            rule.audience == NotificationAudience.BUYER.value
            and effective_mode == NotificationChannelMode.USER_WHATSAPP.value
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Real customer (buyer) rules must use SPR Official WhatsApp or Direct SMS — Personal WhatsApp is not permitted.",
            )
        updates: dict[str, object] = {}
        if payload.default_mode is not None:
            updates["default_mode"] = payload.default_mode.value
        if payload.is_enabled is not None:
            updates["is_enabled"] = payload.is_enabled
        if payload.default_recipient_roles is not None:
            unique_roles = list(dict.fromkeys(r.value for r in payload.default_recipient_roles))
            if (
                effective_mode == NotificationChannelMode.USER_WHATSAPP.value
                and len(unique_roles) > 1
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Portal User's WhatsApp can target only 1 recipient role per click.",
                )
            updates["default_recipient_roles"] = unique_roles
        elif (
            payload.default_mode == NotificationChannelMode.USER_WHATSAPP
            and len(rule.default_recipient_roles or []) > 1
        ):
            updates["default_recipient_roles"] = [rule.default_recipient_roles[0]]
        if payload.whatsapp_template_name is not None:
            updates["whatsapp_template_name"] = (
                payload.whatsapp_template_name.strip() or None
            )
        if payload.sms_dlt_template_id is not None:
            updates["sms_dlt_template_id"] = payload.sms_dlt_template_id.strip() or None
        if payload.message_template is not None:
            updates["message_template"] = payload.message_template.strip()
        updated = self.rules.update(rule, updates)
        return to_rule_response(updated)

    def dispatch(
        self,
        payload: NotificationDispatchRequest,
        user: User | None = None,
        *,
        respect_disabled_rule: bool = False,
        resent_from_log_id: int | None = None,
    ) -> NotificationDispatchResponse:
        """Dispatch a notification through one of the 3 modes and write audit log."""
        rule = self._get_rule_or_404(payload.event_key)

        if user and user.role == UserRole.SITE_ENGINEER.value and rule.is_financial:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Site Engineers cannot dispatch financial, sales, or payout notifications.",
            )
        if user and payload.project_id is not None:
            ProjectService._ensure_project_access(user, payload.project_id)

        recipient_name = payload.recipient_name.strip()
        recipient_phone = payload.recipient_phone.strip()
        recipient_role = payload.recipient_role

        if not recipient_phone and payload.target_role is not None:
            candidates = self.resolve_target_users_for_role(
                payload.target_role, payload.project_id
            )
            if not candidates:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No active staff user found for role '{_ROLE_LABELS.get(payload.target_role, payload.target_role.value)}'.",
                )
            chosen = candidates[0]
            recipient_name = recipient_name or chosen.full_name
            recipient_phone = chosen.phone
            recipient_role = recipient_role or chosen.role

        if not recipient_name:
            recipient_name = (
                _ROLE_LABELS[payload.target_role]
                if payload.target_role
                else "Recipient"
            )

        mode = payload.channel_mode or NotificationChannelMode(rule.default_mode)
        if (
            _is_customer_target(rule, recipient_role)
            and mode == NotificationChannelMode.USER_WHATSAPP
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Messages to real customers (buyers) can only be sent via SPR Official WhatsApp (+ SMS fallback) or Direct SMS.",
            )
        raw_context = {
            "portal_url": settings.PORTAL_PUBLIC_URL,
            "recipient_name": recipient_name,
            "recipient_phone": recipient_phone,
            **{k: ("-" if v is None else v) for k, v in payload.context.items()},
        }
        if payload.custom_message and payload.custom_message.strip():
            rendered = payload.custom_message.strip()
        else:
            rendered = rule.message_template.format_map(_SafeFormatMap(raw_context))
        rendered = redact_message_for_role(rendered, recipient_role)

        normalized_phone = normalize_indian_phone(recipient_phone)
        if respect_disabled_rule and not rule.is_enabled:
            log = self.logs.create(
                NotificationLog(
                    project_id=payload.project_id,
                    event_key=rule.event_key,
                    category=rule.category,
                    channel_mode=mode.value,
                    recipient_name=recipient_name,
                    recipient_phone=normalized_phone or recipient_phone,
                    recipient_role=recipient_role,
                    message_text=rendered,
                    whatsapp_url=None,
                    status=NotificationDeliveryStatus.SKIPPED.value,
                    provider_name="rule_disabled",
                    fallback_used=False,
                    error_message="Event rule disabled by Owner.",
                    reference_type=payload.reference_type,
                    reference_id=payload.reference_id,
                    is_financial=rule.is_financial,
                    triggered_by_user_id=user.id if user else None,
                    resent_from_log_id=resent_from_log_id,
                )
            )
            return NotificationDispatchResponse(
                log=to_log_response(log),
                whatsapp_url=None,
                rule_disabled=True,
            )

        if len(normalized_phone) < 10:
            log = self.logs.create(
                NotificationLog(
                    project_id=payload.project_id,
                    event_key=rule.event_key,
                    category=rule.category,
                    channel_mode=mode.value,
                    recipient_name=recipient_name,
                    recipient_phone=recipient_phone,
                    recipient_role=recipient_role,
                    message_text=rendered,
                    whatsapp_url=None,
                    status=NotificationDeliveryStatus.FAILED.value,
                    provider_name="validation",
                    fallback_used=False,
                    error_message="Invalid recipient phone number (minimum 10 digits required).",
                    reference_type=payload.reference_type,
                    reference_id=payload.reference_id,
                    is_financial=rule.is_financial,
                    triggered_by_user_id=user.id if user else None,
                    resent_from_log_id=resent_from_log_id,
                )
            )
            return NotificationDispatchResponse(
                log=to_log_response(log),
                whatsapp_url=None,
            )

        whatsapp_url: str | None = None
        delivery_status = NotificationDeliveryStatus.FAILED
        provider_name = "unknown"
        provider_msg_id: str | None = None
        fallback_used = False
        fallback_reason: str | None = None
        error_message: str | None = None

        if mode == NotificationChannelMode.USER_WHATSAPP:
            whatsapp_url = build_whatsapp_deeplink(normalized_phone, rendered)
            delivery_status = NotificationDeliveryStatus.OPENED_IN_USER_WHATSAPP
            provider_name = "portal_user_whatsapp"
        elif mode == NotificationChannelMode.SMS:
            sms_res = self.sms_provider.send(
                phone=normalized_phone,
                message=rendered,
                template_id=rule.sms_dlt_template_id,
            )
            provider_name = sms_res.provider_name
            provider_msg_id = sms_res.provider_message_id
            if sms_res.success:
                delivery_status = NotificationDeliveryStatus.SENT
            else:
                delivery_status = NotificationDeliveryStatus.FAILED
                error_message = sms_res.error_message
        else:
            wa_res = self.whatsapp_provider.send(
                phone=normalized_phone,
                message=rendered,
                template_id=rule.whatsapp_template_name,
            )
            if wa_res.success:
                delivery_status = NotificationDeliveryStatus.SENT
                provider_name = wa_res.provider_name
                provider_msg_id = wa_res.provider_message_id
            else:
                fallback_used = True
                fallback_reason = wa_res.error_message or "WhatsApp delivery failed"
                sms_res = self.sms_provider.send(
                    phone=normalized_phone,
                    message=rendered,
                    template_id=rule.sms_dlt_template_id,
                )
                provider_name = sms_res.provider_name
                provider_msg_id = sms_res.provider_message_id
                if sms_res.success:
                    delivery_status = NotificationDeliveryStatus.FALLBACK_SMS_SENT
                else:
                    delivery_status = NotificationDeliveryStatus.FAILED
                    error_message = (
                        f"WhatsApp: {fallback_reason}; SMS: {sms_res.error_message}"
                    )[:500]

        log = self.logs.create(
            NotificationLog(
                project_id=payload.project_id,
                event_key=rule.event_key,
                category=rule.category,
                channel_mode=mode.value,
                recipient_name=recipient_name,
                recipient_phone=normalized_phone,
                recipient_role=recipient_role,
                message_text=rendered,
                whatsapp_url=whatsapp_url,
                status=delivery_status.value,
                provider_name=provider_name,
                provider_message_id=provider_msg_id,
                fallback_used=fallback_used,
                fallback_reason=fallback_reason,
                error_message=error_message,
                reference_type=payload.reference_type,
                reference_id=payload.reference_id,
                is_financial=rule.is_financial,
                triggered_by_user_id=user.id if user else None,
                resent_from_log_id=resent_from_log_id,
            )
        )
        return NotificationDispatchResponse(
            log=to_log_response(log),
            whatsapp_url=whatsapp_url,
        )

    def dispatch_non_blocking(
        self,
        payload: NotificationDispatchRequest,
        user: User | None = None,
    ) -> None:
        """Fire-and-forget wrapper used by ERP domain mutations so notifications never fail core writes."""
        if not isinstance(self.db, Session):
            return
        try:
            self.dispatch(payload, user, respect_disabled_rule=True)
        except Exception as exc:  # pragma: no cover - defensive non-blocking guard
            logger.warning("Non-blocking notification skipped (%s): %s", payload.event_key, exc)

    def dispatch_to_rule_targets_non_blocking(
        self,
        *,
        event_key: str,
        project_id: int | None,
        context: dict[str, Any],
        reference_type: str | None = None,
        reference_id: int | None = None,
        user: User | None = None,
    ) -> None:
        """Resolve configured internal target roles (`project_owner`->`owner` fallback) and dispatch."""
        if not isinstance(self.db, Session):
            return
        try:
            rule = self._get_rule_or_404(event_key)
            roles = [
                UserRole(r) for r in (rule.default_recipient_roles or [UserRole.OWNER.value])
            ]
            seen_ids: set[int] = set()
            for role in roles:
                for recipient in self.resolve_target_users_for_role(role, project_id):
                    if recipient.id in seen_ids:
                        continue
                    seen_ids.add(recipient.id)
                    self.dispatch(
                        NotificationDispatchRequest(
                            event_key=event_key,
                            project_id=project_id,
                            recipient_name=recipient.full_name,
                            recipient_phone=recipient.phone,
                            recipient_role=recipient.role,
                            context=context,
                            reference_type=reference_type,
                            reference_id=reference_id,
                        ),
                        user,
                        respect_disabled_rule=True,
                    )
        except Exception as exc:  # pragma: no cover - defensive non-blocking guard
            logger.warning("Non-blocking target notification skipped (%s): %s", event_key, exc)

    def list_logs(
        self,
        user: User,
        *,
        project_id: int | None = None,
        category: NotificationCategory | None = None,
        channel_mode: NotificationChannelMode | None = None,
        status_filter: NotificationDeliveryStatus | None = None,
        search: str | None = None,
        limit: int = 100,
    ) -> list[NotificationLogResponse]:
        """List audit logs with financial isolation enforced for Site Engineers."""
        exclude_financial = user.role == UserRole.SITE_ENGINEER.value
        scoped_project_ids: list[int] | None = None
        if user.role == UserRole.PROJECT_OWNER.value:
            if project_id is not None:
                ProjectService._ensure_project_access(user, project_id)
            else:
                assigned = list(user.assigned_project_ids or [])
                if not assigned:
                    return []
                scoped_project_ids = assigned
        rows = self.logs.list_filtered(
            project_id=project_id,
            project_ids=scoped_project_ids,
            category=category.value if category else None,
            channel_mode=channel_mode.value if channel_mode else None,
            status=status_filter.value if status_filter else None,
            search=search,
            exclude_financial=exclude_financial,
            limit=limit,
        )
        return [to_log_response(r) for r in rows]

    def resend_log(
        self,
        log_id: int,
        user: User,
        channel_mode_override: NotificationChannelMode | None = None,
    ) -> NotificationDispatchResponse:
        """Resend a logged notification, optionally switching between the 3 modes."""
        existing = self.logs.get(log_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification log entry not found.",
            )
        if user.role == UserRole.SITE_ENGINEER.value and existing.is_financial:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Site Engineers cannot access or resend financial notifications.",
            )
        if user.role == UserRole.PROJECT_OWNER.value:
            if existing.project_id is None:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Project Owners can only resend notifications for assigned projects.",
                )
            ProjectService._ensure_project_access(user, existing.project_id)
        return self.dispatch(
            NotificationDispatchRequest(
                event_key=existing.event_key,
                project_id=existing.project_id,
                recipient_name=existing.recipient_name,
                recipient_phone=existing.recipient_phone,
                recipient_role=existing.recipient_role,
                channel_mode=channel_mode_override
                or NotificationChannelMode(existing.channel_mode),
                custom_message=existing.message_text,
                reference_type=existing.reference_type,
                reference_id=existing.reference_id,
            ),
            user,
            resent_from_log_id=existing.id,
        )

    def get_hub_board(
        self,
        user: User,
        *,
        project_id: int | None = None,
        category: NotificationCategory | None = None,
        channel_mode: NotificationChannelMode | None = None,
        status_filter: NotificationDeliveryStatus | None = None,
        search: str | None = None,
    ) -> NotificationHubBoardResponse:
        """Fetch audit log KPIs, filtered logs, and rules (Owner / Project Owner / Accounts & Sales)."""
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        logs = self.list_logs(
            user,
            project_id=project_id,
            category=category,
            channel_mode=channel_mode,
            status_filter=status_filter,
            search=search,
            limit=150,
        )
        rules = self.list_rules(user)
        return NotificationHubBoardResponse(
            provider_mode=settings.NOTIFICATION_PROVIDER,
            total_count=len(logs),
            sent_count=sum(
                1 for item in logs if item.status == NotificationDeliveryStatus.SENT
            ),
            fallback_sms_count=sum(
                1
                for item in logs
                if item.status == NotificationDeliveryStatus.FALLBACK_SMS_SENT
            ),
            user_whatsapp_count=sum(
                1
                for item in logs
                if item.status == NotificationDeliveryStatus.OPENED_IN_USER_WHATSAPP
            ),
            failed_count=sum(
                1 for item in logs if item.status == NotificationDeliveryStatus.FAILED
            ),
            logs=logs,
            rules=rules,
        )

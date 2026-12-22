from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.faq_seed_data import DEFAULT_FAQ_ITEMS
from app.db.models.faq_item import FaqItem, FaqModule
from app.db.models.user import User, UserRole
from app.db.repositories.faq_item_repository import FaqItemRepository
from app.models.faq import (
    FaqItemCreateRequest,
    FaqItemResponse,
    FaqItemUpdateRequest,
)
from app.services.rbac_service import RBACService

ROLE_ALLOWED_ROUTE_PREFIXES: dict[UserRole, tuple[str, ...] | None] = {
    UserRole.OWNER: None,
    UserRole.PROJECT_OWNER: (
        "/dashboard",
        "/projects",
        "/construction",
        "/inventory",
        "/contractors",
        "/vendors",
        "/approvals",
        "/inventory-sales",
        "/collections",
        "/documents",
        "/notifications",
        "/faq",
    ),
    UserRole.SITE_ENGINEER: ("/dashboard", "/projects", "/construction", "/inventory", "/faq"),
    UserRole.ACCOUNTS_SALES: (
        "/dashboard",
        "/projects",
        "/construction",
        "/inventory",
        "/contractors",
        "/vendors",
        "/inventory-sales",
        "/collections",
        "/documents",
        "/notifications",
        "/faq",
    ),
}


def is_route_allowed(role: UserRole, route: str | None) -> bool:
    if not route:
        return True
    prefixes = ROLE_ALLOWED_ROUTE_PREFIXES[role]
    if prefixes is None:
        return True
    path = route.split("?", 1)[0]
    return any(path == p or path.startswith(f"{p}/") for p in prefixes)


def to_faq_response(item: FaqItem, role: UserRole = UserRole.OWNER) -> FaqItemResponse:
    route_ok = is_route_allowed(role, item.action_route)
    return FaqItemResponse(
        id=item.id,
        question=item.question,
        answer_summary=item.answer_summary,
        steps=list(item.steps or []),
        module=FaqModule(item.module),
        target_roles=[UserRole(r) for r in (item.target_roles or [])],
        action_label=item.action_label if route_ok and item.action_route else None,
        action_route=item.action_route if route_ok else None,
        keywords=item.keywords,
        sort_order=item.sort_order,
        is_active=item.is_active,
        updated_at=item.updated_at,
    )


class FaqService:
    """Role-aware Help & FAQ action guides with Owner-managed SOP entries."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.faqs = FaqItemRepository(db)

    def ensure_default_faqs(self) -> int:
        """Idempotently insert missing defaults and sync system-seeded rows."""
        new_items: list[FaqItem] = []
        synced_count = 0

        for spec in DEFAULT_FAQ_ITEMS:
            question = str(spec["question"])
            answer_summary = str(spec["answer_summary"])
            steps = list(spec["steps"])
            module = str(spec["module"])
            target_roles = sorted({str(r) for r in spec["target_roles"]})
            action_label = spec.get("action_label")
            action_route = spec.get("action_route")
            keywords = spec.get("keywords")
            sort_order = int(spec.get("sort_order", 100))

            existing = self.faqs.get_by_question(question)
            if not existing:
                new_items.append(
                    FaqItem(
                        question=question,
                        answer_summary=answer_summary,
                        steps=steps,
                        module=module,
                        target_roles=target_roles,
                        action_label=action_label,
                        action_route=action_route,
                        keywords=keywords,
                        sort_order=sort_order,
                        is_active=True,
                    )
                )
                continue

            # Never overwrite Owner-authored custom SOPs.
            if existing.created_by_user_id is not None:
                continue

            updates: dict[str, object] = {}
            if existing.answer_summary != answer_summary:
                updates["answer_summary"] = answer_summary
            if list(existing.steps or []) != steps:
                updates["steps"] = steps
            if existing.module != module:
                updates["module"] = module
            if sorted({str(r) for r in (existing.target_roles or [])}) != target_roles:
                updates["target_roles"] = target_roles
            if existing.action_label != action_label:
                updates["action_label"] = action_label
            if existing.action_route != action_route:
                updates["action_route"] = action_route
            if existing.keywords != keywords:
                updates["keywords"] = keywords
            if existing.sort_order != sort_order:
                updates["sort_order"] = sort_order

            if updates:
                self.faqs.update(existing, updates)
                synced_count += 1

        self.faqs.create_many(new_items)
        active_questions = {str(spec["question"]) for spec in DEFAULT_FAQ_ITEMS}
        removed_count = self.faqs.delete_obsolete_system_rows(active_questions)
        return len(new_items) + synced_count + (removed_count if isinstance(removed_count, int) else 0)

    def list_for_user(
        self,
        user: User,
        query: str | None = None,
        module: FaqModule | None = None,
        include_inactive: bool = False,
    ) -> list[FaqItemResponse]:
        if self.faqs.count_all() == 0:
            self.ensure_default_faqs()

        role = UserRole(user.role)
        show_inactive = include_inactive and role == UserRole.OWNER
        items = self.faqs.list_all(active_only=not show_inactive)

        q = (query or "").strip().lower()
        results: list[FaqItemResponse] = []
        for item in items:
            if role == UserRole.PROJECT_OWNER:
                allowed = set(item.target_roles or [])
                if (
                    UserRole.PROJECT_OWNER.value not in allowed
                    and UserRole.ACCOUNTS_SALES.value not in allowed
                    and UserRole.SITE_ENGINEER.value not in allowed
                ):
                    continue
                if item.action_route and not is_route_allowed(role, item.action_route):
                    continue
            elif role != UserRole.OWNER and role.value not in (item.target_roles or []):
                continue
            if module and item.module != module.value:
                continue
            if q:
                haystack = " ".join(
                    [item.question, item.answer_summary, item.keywords or "", " ".join(item.steps or [])]
                ).lower()
                if not all(term in haystack for term in q.split()):
                    continue
            results.append(to_faq_response(item, role))
        return results

    def _require_owner(self, user: User) -> None:
        RBACService.require_roles(user, (UserRole.OWNER,))

    def _require_unique_question(self, question: str, exclude_id: int | None = None) -> None:
        existing = self.faqs.get_by_question(question)
        if existing and existing.id != exclude_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An FAQ with this question already exists.",
            )

    def create_faq(self, payload: FaqItemCreateRequest, user: User) -> FaqItem:
        self._require_owner(user)
        question = payload.question.strip()
        self._require_unique_question(question)
        return self.faqs.create(
            FaqItem(
                question=question,
                answer_summary=payload.answer_summary.strip(),
                steps=payload.steps,
                module=payload.module.value,
                target_roles=sorted({r.value for r in payload.target_roles}),
                action_label=(payload.action_label or "").strip() or None,
                action_route=payload.action_route,
                keywords=(payload.keywords or "").strip() or None,
                sort_order=payload.sort_order,
                is_active=True,
                created_by_user_id=user.id,
            )
        )

    def update_faq(self, faq_id: int, payload: FaqItemUpdateRequest, user: User) -> FaqItem:
        self._require_owner(user)
        item = self.faqs.get(faq_id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="FAQ not found.")

        updates: dict[str, object] = {}
        if payload.question is not None:
            question = payload.question.strip()
            self._require_unique_question(question, exclude_id=item.id)
            updates["question"] = question
        if payload.answer_summary is not None:
            updates["answer_summary"] = payload.answer_summary.strip()
        if payload.steps is not None:
            updates["steps"] = [s.strip() for s in payload.steps if s and s.strip()]
        if payload.module is not None:
            updates["module"] = payload.module.value
        if payload.target_roles is not None:
            updates["target_roles"] = sorted({r.value for r in payload.target_roles})
        if "action_label" in payload.model_fields_set:
            updates["action_label"] = (payload.action_label or "").strip() or None
        if "action_route" in payload.model_fields_set:
            updates["action_route"] = payload.action_route
        if payload.keywords is not None:
            updates["keywords"] = payload.keywords.strip() or None
        if payload.sort_order is not None:
            updates["sort_order"] = payload.sort_order
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active
        return self.faqs.update(item, updates)

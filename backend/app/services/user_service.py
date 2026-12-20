from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.user import User, UserRole
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.user_session_repository import UserSessionRepository
from app.models.user import UserCreateRequest, UserUpdateRequest
from app.services.auth_service import hash_password, normalize_phone

_COMPANY_WIDE_ROLES = (UserRole.OWNER, UserRole.ACCOUNTS_SALES)


class UserService:
    """Owner-managed staff directory business logic."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.sessions = UserSessionRepository(db)

    def list_users(self, skip: int = 0, limit: int = 100) -> list[User]:
        return self.users.list_users(skip=skip, limit=limit)

    def create_user(self, payload: UserCreateRequest) -> User:
        normalized = normalize_phone(payload.phone)
        if self.users.get_by_phone(normalized):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this mobile number already exists.",
            )
        assigned_projects = (
            []
            if payload.role in _COMPANY_WIDE_ROLES
            else list(dict.fromkeys(payload.assigned_project_ids))
        )
        if payload.role == UserRole.PROJECT_OWNER and not assigned_projects:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assign at least one project for a Project Owner account.",
            )
        user = User(
            full_name=payload.full_name.strip(),
            phone=normalized,
            email=payload.email.strip() if payload.email else None,
            role=payload.role.value,
            password_hash=hash_password(payload.password),
            assigned_project_ids=assigned_projects,
            is_active=payload.is_active,
        )
        return self.users.create(user)

    def update_user(
        self, user_id: int, payload: UserUpdateRequest, acting_user: User
    ) -> User:
        target = self.users.get(user_id)
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        next_role = payload.role if payload.role is not None else UserRole(target.role)
        next_is_active = (
            payload.is_active if payload.is_active is not None else target.is_active
        )

        if target.id == acting_user.id:
            if payload.is_active is False:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Owner cannot deactivate their own active account.",
                )
            if payload.role is not None and payload.role != UserRole.OWNER:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Owner cannot demote their own role.",
                )

        if (
            target.role == UserRole.OWNER.value
            and target.is_active
            and (next_role != UserRole.OWNER or not next_is_active)
            and self.users.count_active_owners() <= 1
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one active Owner account is required.",
            )

        current_projects = list(target.assigned_project_ids or [])
        candidate_projects = (
            list(dict.fromkeys(payload.assigned_project_ids))
            if payload.assigned_project_ids is not None
            else current_projects
        )
        if next_role in _COMPANY_WIDE_ROLES:
            resolved_projects: list[int] = []
        else:
            resolved_projects = candidate_projects
            if next_role == UserRole.PROJECT_OWNER and not resolved_projects:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assign at least one project for a Project Owner account.",
                )

        updates: dict[str, object] = {}
        if payload.full_name is not None:
            updates["full_name"] = payload.full_name.strip()
        if payload.email is not None:
            updates["email"] = payload.email.strip() or None
        if payload.role is not None:
            updates["role"] = payload.role.value
        if payload.password is not None:
            updates["password_hash"] = hash_password(payload.password)
        if (
            payload.assigned_project_ids is not None
            or resolved_projects != current_projects
        ):
            updates["assigned_project_ids"] = resolved_projects
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active

        access_changed = (
            (payload.role is not None and payload.role.value != target.role)
            or (
                payload.is_active is not None
                and payload.is_active != target.is_active
            )
            or (
                "assigned_project_ids" in updates
                and updates["assigned_project_ids"] != current_projects
            )
            or (payload.password is not None)
        )

        updated = self.users.update(target, updates)
        if access_changed:
            self.sessions.revoke_all_for_user(updated.id)
        return updated

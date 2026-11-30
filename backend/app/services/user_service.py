from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.user import User, UserRole
from app.db.repositories.user_repository import UserRepository
from app.models.user import UserCreateRequest, UserUpdateRequest
from app.services.auth_service import hash_password, normalize_phone


class UserService:
    """Owner-managed staff directory business logic."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)

    def list_users(self, skip: int = 0, limit: int = 100) -> list[User]:
        return self.users.list_users(skip=skip, limit=limit)

    def create_user(self, payload: UserCreateRequest) -> User:
        normalized = normalize_phone(payload.phone)
        if self.users.get_by_phone(normalized):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this mobile number already exists.",
            )
        user = User(
            full_name=payload.full_name.strip(),
            phone=normalized,
            email=payload.email.strip() if payload.email else None,
            role=payload.role.value,
            password_hash=hash_password(payload.password),
            assigned_project_ids=list(payload.assigned_project_ids),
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

        updates: dict[str, object] = {}
        if payload.full_name is not None:
            updates["full_name"] = payload.full_name.strip()
        if payload.email is not None:
            updates["email"] = payload.email.strip() or None
        if payload.role is not None:
            updates["role"] = payload.role.value
        if payload.password is not None:
            updates["password_hash"] = hash_password(payload.password)
        if payload.assigned_project_ids is not None:
            updates["assigned_project_ids"] = list(payload.assigned_project_ids)
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active

        return self.users.update(target, updates)

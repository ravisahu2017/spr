from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.models.user import UserCreateRequest, UserResponse, UserUpdateRequest
from app.services.auth_service import to_user_response
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserResponse])
def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    _: User = Depends(require_roles(UserRole.OWNER)),
    db: Session = Depends(get_db),
) -> list[UserResponse]:
    """List all staff accounts (Owner / Super Admin only)."""
    users = UserService(db).list_users(skip=skip, limit=limit)
    return [to_user_response(user) for user in users]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    _: User = Depends(require_roles(UserRole.OWNER)),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Create a new staff account (Owner / Super Admin only)."""
    user = UserService(db).create_user(payload)
    return to_user_response(user)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    acting_user: User = Depends(require_roles(UserRole.OWNER)),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update a staff user's role, active status, or project assignments (Owner only)."""
    user = UserService(db).update_user(user_id, payload, acting_user)
    return to_user_response(user)

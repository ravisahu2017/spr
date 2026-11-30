from collections.abc import Callable
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.services.auth_service import AuthService
from app.services.rbac_service import RBACService

SESSION_COOKIE_NAME = "session_token"


def extract_session_token(request: Request) -> str | None:
    """Extract session token from Authorization Bearer, X-Session-Token, or cookie."""
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token

    header_token = request.headers.get("X-Session-Token")
    if header_token and header_token.strip():
        return header_token.strip()

    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token and cookie_token.strip():
        return cookie_token.strip()

    return None


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    """Validate active session token and return authenticated staff user."""
    token = extract_session_token(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return AuthService(db).authenticate_token(token)


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    """Dependency enforcing that the current user holds one of the allowed roles."""

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        RBACService.require_roles(current_user, allowed_roles)
        return current_user

    return dependency


def require_capability(capability: str) -> Callable[[User], User]:
    """Dependency enforcing a named RBAC capability on the current user."""

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        RBACService.require_capability(current_user, capability)
        return current_user

    return dependency

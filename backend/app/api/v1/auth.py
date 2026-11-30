from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import SESSION_COOKIE_NAME, extract_session_token, get_current_user
from app.core.config import settings
from app.db.models.user import User
from app.db.session import get_db
from app.models.auth import AuthSessionResponse, LoginRequest, LogoutResponse
from app.models.user import UserResponse
from app.services.auth_service import SESSION_TTL_DAYS, AuthService, to_user_response

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AuthSessionResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Authenticate a staff user and issue a session cookie + bearer token."""
    raw_token, session, user = AuthService(db).login(payload.phone, payload.password)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=settings.APP_ENV == "production",
        max_age=SESSION_TTL_DAYS * 24 * 60 * 60,
        path="/",
    )
    return AuthSessionResponse(
        session_token=raw_token,
        expires_at=session.expires_at,
        user=to_user_response(user),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user profile and RBAC capabilities."""
    return to_user_response(current_user)


@router.post("/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> LogoutResponse:
    """Revoke the current session token and clear the session cookie."""
    token = extract_session_token(request)
    logged_out = AuthService(db).logout(token) if token else False
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return LogoutResponse(logged_out=logged_out)

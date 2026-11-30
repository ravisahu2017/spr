from datetime import datetime
from pydantic import BaseModel, Field

from app.models.user import UserResponse


class LoginRequest(BaseModel):
    """Local phone + password sign-in payload (OTP deferred to T3.1)."""

    phone: str = Field(min_length=8, max_length=20)
    password: str = Field(min_length=1, max_length=128)


class AuthSessionResponse(BaseModel):
    """Authenticated session payload returned upon login."""

    session_token: str
    expires_at: datetime
    user: UserResponse


class LogoutResponse(BaseModel):
    """Logout acknowledgement."""

    logged_out: bool

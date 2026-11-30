from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.user import User, UserRole
from app.db.models.user_session import UserSession
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.user_session_repository import UserSessionRepository
from app.models.user import UserResponse
from app.services.rbac_service import RBACService

SESSION_TTL_DAYS = 7


def hash_password(password: str) -> str:
    """Hash a plaintext password using scrypt with a random 16-byte salt."""
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt hash."""
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    salt = bytes.fromhex(parts[1])
    expected = bytes.fromhex(parts[2])
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return hmac.compare_digest(derived, expected)


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hex digest for session token lookup."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def normalize_phone(phone: str) -> str:
    return phone.strip().replace(" ", "").replace("-", "")


def to_user_response(user: User) -> UserResponse:
    role = UserRole(user.role)
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        phone=user.phone,
        email=user.email,
        role=role,
        assigned_project_ids=list(user.assigned_project_ids or []),
        is_active=user.is_active,
        capabilities=RBACService.get_capabilities(role),
        created_at=user.created_at,
    )


class AuthService:
    """Handles local staff login, token validation, logout, and dev seeding."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.sessions = UserSessionRepository(db)

    def login(self, phone: str, password: str) -> tuple[str, UserSession, User]:
        user = self.users.get_by_phone(normalize_phone(phone))
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid mobile number or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated. Contact the Owner.",
            )

        raw_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_TTL_DAYS)
        session = UserSession(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=expires_at,
            revoked=False,
        )
        created_session = self.sessions.create(session)
        return raw_token, created_session, user

    def authenticate_token(self, raw_token: str) -> User:
        session = self.sessions.get_active_by_token_hash(hash_token(raw_token))
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session.",
            )
        user = self.users.get(session.user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account unavailable.",
            )
        return user

    def logout(self, raw_token: str) -> bool:
        return self.sessions.revoke_by_token_hash(hash_token(raw_token))

    def seed_default_dev_users(self) -> None:
        """Create default staff accounts in development when no users exist."""
        if settings.APP_ENV != "development" or self.users.count_users() > 0:
            return

        defaults = [
            ("Rajesh Sharma", "9999000001", "owner@sprhomes.in", UserRole.OWNER, "owner123"),
            (
                "Amit Verma",
                "9999000002",
                "engineer@sprhomes.in",
                UserRole.SITE_ENGINEER,
                "engineer123",
            ),
            (
                "Priya Gupta",
                "9999000003",
                "sales@sprhomes.in",
                UserRole.ACCOUNTS_SALES,
                "sales123",
            ),
        ]
        for full_name, phone, email, role, password in defaults:
            self.users.create(
                User(
                    full_name=full_name,
                    phone=phone,
                    email=email,
                    role=role.value,
                    password_hash=hash_password(password),
                    assigned_project_ids=[],
                    is_active=True,
                )
            )

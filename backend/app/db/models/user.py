from enum import Enum
from sqlalchemy import JSON, Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class UserRole(str, Enum):
    """Supported staff roles for SPR Infra Homes ERP."""

    OWNER = "owner"
    PROJECT_OWNER = "project_owner"
    SITE_ENGINEER = "site_engineer"
    ACCOUNTS_SALES = "accounts_sales"


class User(TimestampMixin, Base):
    """Staff user account with role and project assignments."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    assigned_project_ids: Mapped[list[int]] = mapped_column(
        JSON, default=list, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

from enum import Enum
from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class FaqModule(str, Enum):
    """ERP module an FAQ action guide belongs to."""

    PROJECTS = "projects"
    CONSTRUCTION = "construction"
    INVENTORY = "inventory"
    CONTRACTORS = "contractors"
    VENDORS = "vendors"
    UNIT_SALES = "unit_sales"
    COLLECTIONS = "collections"
    DOCUMENTS = "documents"
    STAFF = "staff"
    ACCOUNT = "account"


class FaqItem(TimestampMixin, Base):
    """Role-targeted, action-oriented how-to guide shown in the Help & FAQ center."""

    __tablename__ = "faq_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    answer_summary: Mapped[str] = mapped_column(Text, nullable=False)
    steps: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    module: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    target_roles: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    action_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    action_route: Mapped[str | None] = mapped_column(String(120), nullable=True)
    keywords: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

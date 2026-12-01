from datetime import date
from sqlalchemy import Date, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class SiteProgressLog(TimestampMixin, Base):
    """Immutable daily progress & labor headcount log submitted by Site Engineers."""

    __tablename__ = "site_progress_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    milestone_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("project_milestones.id", ondelete="CASCADE"), index=True, nullable=False
    )
    logged_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    log_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    completion_percentage: Mapped[int] = mapped_column(Integer, nullable=False)
    masons_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    helpers_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    electricians_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    plumbers_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    photos = relationship(
        "SitePhoto",
        back_populates="progress_log",
        cascade="all, delete-orphan",
        order_by="SitePhoto.id.asc()",
    )
    logged_by = relationship("User")
    milestone = relationship("ProjectMilestone")

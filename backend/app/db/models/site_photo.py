from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class SitePhoto(TimestampMixin, Base):
    """Timestamped construction site photo linked to a progress log."""

    __tablename__ = "site_photos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    progress_log_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("site_progress_logs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    milestone_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("project_milestones.id", ondelete="CASCADE"), index=True, nullable=False
    )
    uploaded_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    caption: Mapped[str | None] = mapped_column(String(255), nullable=True)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    progress_log = relationship("SiteProgressLog", back_populates="photos")

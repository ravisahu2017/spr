from datetime import date
from enum import Enum
from sqlalchemy import Date, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class ProjectStatus(str, Enum):
    """Lifecycle status of an SPR Infra Homes development project."""

    PLANNING = "planning"
    UNDER_CONSTRUCTION = "under_construction"
    COMPLETED = "completed"


class Project(TimestampMixin, Base):
    """Real estate development project master record."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    plot_address: Mapped[str] = mapped_column(String(500), nullable=False)
    total_plot_area_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    total_floors: Mapped[int] = mapped_column(Integer, nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    target_completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default=ProjectStatus.PLANNING.value, index=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    floors = relationship(
        "BuildingFloor",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="BuildingFloor.sort_order.asc()",
    )

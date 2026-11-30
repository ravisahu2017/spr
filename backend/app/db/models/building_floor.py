from enum import Enum
from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class FloorType(str, Enum):
    """Physical floor classification within a building."""

    STILT_BASEMENT = "stilt_basement"
    GROUND_SHOPS = "ground_shops"
    RESIDENTIAL_FLOOR = "residential_floor"
    TERRACE = "terrace"


class BuildingFloor(TimestampMixin, Base):
    """Physical floor/level inside a project building."""

    __tablename__ = "building_floors"
    __table_args__ = (
        UniqueConstraint("project_id", "name", name="uq_building_floors_project_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    floor_type: Mapped[str] = mapped_column(String(32), nullable=False)
    floor_number: Mapped[int] = mapped_column(Integer, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    total_units_planned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    project = relationship("Project", back_populates="floors")

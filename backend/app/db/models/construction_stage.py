from enum import Enum
from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class StageScope(str, Enum):
    """Whether a construction stage applies once per project or once per floor."""

    PROJECT = "project"
    FLOOR = "floor"


class ConstructionStage(TimestampMixin, Base):
    """Standardized construction stage template."""

    __tablename__ = "construction_stages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    scope: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

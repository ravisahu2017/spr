from datetime import date
from sqlalchemy import Date, Float, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class MaterialConsumption(TimestampMixin, Base):
    """Daily on-site material consumption ledger entry."""

    __tablename__ = "material_consumptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    floor_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("building_floors.id", ondelete="SET NULL"), index=True, nullable=True
    )
    material_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("materials.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    consumption_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    quantity_consumed: Mapped[float] = mapped_column(Float, nullable=False)
    logged_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    purpose_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    material = relationship("Material")
    floor = relationship("BuildingFloor")
    logged_by = relationship("User")

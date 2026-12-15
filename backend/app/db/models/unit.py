from datetime import datetime
from enum import Enum
from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class UnitType(str, Enum):
    """Sellable residential flat or commercial shop configuration."""

    ONE_BHK = "1_bhk"
    TWO_BHK = "2_bhk"
    THREE_BHK = "3_bhk"
    FOUR_BHK = "4_bhk"
    FIVE_BHK = "5_bhk"
    SHOP = "shop"


class UnitStatus(str, Enum):
    """Inventory availability lifecycle of a unit."""

    AVAILABLE = "available"
    ON_HOLD = "on_hold"
    BOOKED = "booked"
    SOLD = "sold"


class Unit(TimestampMixin, Base):
    """Individual flat or commercial shop mapped to a project building floor."""

    __tablename__ = "units"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "unit_number", name="uq_units_project_unit_number"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    floor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("building_floors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    unit_number: Mapped[str] = mapped_column(String(40), nullable=False)
    unit_type: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    carpet_area_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    super_built_up_area_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    facing: Mapped[str | None] = mapped_column(String(40), nullable=True)
    rate_per_sqft: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    plc_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    parking_charges: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default=UnitStatus.AVAILABLE.value, index=True, nullable=False
    )
    hold_prospect_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    hold_prospect_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    hold_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    hold_placed_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    hold_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    hold_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    booked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sold_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    buyer_name_ref: Mapped[str | None] = mapped_column(String(150), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    project = relationship("Project")
    floor = relationship("BuildingFloor")
    hold_placed_by = relationship("User", foreign_keys=[hold_placed_by_user_id])

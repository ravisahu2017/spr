from datetime import date
from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class UnitCostSheet(TimestampMixin, Base):
    """Saved itemized pricing quotation for a sellable flat or shop."""

    __tablename__ = "unit_cost_sheets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quote_number: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    unit_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("units.id", ondelete="CASCADE"), index=True, nullable=False
    )
    prospect_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    prospect_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    unit_area_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    base_rate_per_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    negotiated_rate_per_sqft: Mapped[float | None] = mapped_column(Float, nullable=True)
    effective_rate_per_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    base_price: Mapped[float] = mapped_column(Float, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    plc_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    parking_charges: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    taxable_subtotal: Mapped[float] = mapped_column(Float, nullable=False)
    gst_percentage: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    gst_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    maintenance_deposit: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_payable: Mapped[float] = mapped_column(Float, nullable=False)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )

    project = relationship("Project")
    unit = relationship("Unit")
    created_by = relationship("User")

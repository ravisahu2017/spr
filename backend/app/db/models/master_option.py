from enum import Enum
from sqlalchemy import Boolean, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class MasterCategory(str, Enum):
    """Configurable ERP dropdown categories managed by the Owner."""

    CONTRACTOR_TRADE = "contractor_trade"
    UNIT_TYPE = "unit_type"
    UNIT_FACING = "unit_facing"
    PAYMENT_MODE = "payment_mode"
    HOLD_DURATION = "hold_duration"
    GST_SLAB = "gst_slab"
    MATERIAL_CATEGORY = "material_category"
    MATERIAL_UNIT = "material_unit"


class MasterOption(TimestampMixin, Base):
    """Owner-configurable dropdown option stored in PostgreSQL."""

    __tablename__ = "master_options"
    __table_args__ = (
        UniqueConstraint("category", "code", name="uq_master_options_category_code"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

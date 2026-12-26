from datetime import date
from enum import Enum
from sqlalchemy import Boolean, Date, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class VendorType(str, Enum):
    """Trade or supply specialization of a contractor/vendor."""

    CIVIL_CONTRACTOR = "civil_contractor"
    ELECTRICAL_CONTRACTOR = "electrical_contractor"
    PLUMBING_CONTRACTOR = "plumbing_contractor"
    FLOORING_CONTRACTOR = "flooring_contractor"
    MATERIAL_SUPPLIER = "material_supplier"
    OTHER = "other"


CONTRACTOR_VENDOR_TYPES: tuple[str, ...] = (
    VendorType.CIVIL_CONTRACTOR.value,
    VendorType.ELECTRICAL_CONTRACTOR.value,
    VendorType.PLUMBING_CONTRACTOR.value,
    VendorType.FLOORING_CONTRACTOR.value,
    VendorType.OTHER.value,
)
SUPPLIER_VENDOR_TYPES: tuple[str, ...] = (VendorType.MATERIAL_SUPPLIER.value,)


class VendorContractor(TimestampMixin, Base):
    """Contractor and material supplier directory entry."""

    __tablename__ = "vendor_contractors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    vendor_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    contact_person: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pan_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    gst_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    bank_account_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    bank_account_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    bank_ifsc: Mapped[str | None] = mapped_column(String(20), nullable=True)
    bank_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    agreed_rate_summary: Mapped[str | None] = mapped_column(String(255), nullable=True)
    credit_terms_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    supplied_categories: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(80), default="Ghaziabad", nullable=False)
    opening_balance: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    opening_balance_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    opening_balance_notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

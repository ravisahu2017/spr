from datetime import date
from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class VendorPayment(TimestampMixin, Base):
    """Split-mode disbursement recorded against an approved VendorBill."""

    __tablename__ = "vendor_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payment_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    vendor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendor_contractors.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    bill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendor_bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_paid: Mapped[float] = mapped_column(Float, nullable=False)
    payment_mode: Mapped[str] = mapped_column(String(24), nullable=False)
    reference_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    recorded_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    vendor = relationship("VendorContractor")
    bill = relationship("VendorBill", back_populates="payments")
    recorded_by = relationship("User")

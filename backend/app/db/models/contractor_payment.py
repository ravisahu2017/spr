from datetime import date
from enum import Enum
from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class ContractorPaymentMode(str, Enum):
    """Supported payment modes for contractor payouts."""

    NEFT_RTGS = "neft_rtgs"
    CHEQUE = "cheque"
    UPI = "upi"
    CASH = "cash"


class ContractorPayment(TimestampMixin, Base):
    """Individual disbursement recorded against an approved contractor bill."""

    __tablename__ = "contractor_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payment_number: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    vendor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendor_contractors.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    bill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("contractor_bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    payment_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    amount_paid: Mapped[float] = mapped_column(Float, nullable=False)
    payment_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    recorded_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    vendor = relationship("VendorContractor")
    bill = relationship("ContractorBill", back_populates="payments")
    recorded_by = relationship("User")

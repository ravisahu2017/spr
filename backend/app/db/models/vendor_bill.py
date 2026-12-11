from datetime import date, datetime
from enum import Enum
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class VendorBillType(str, Enum):
    """Supported material vendor bill / advance request types."""

    INVOICE = "invoice"
    ADVANCE = "advance"


class VendorBillStatus(str, Enum):
    """Approval and payment status for vendor invoices and PO advances."""

    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    REJECTED = "rejected"


class VendorBill(TimestampMixin, Base):
    """3-way matched supplier tax invoice (PO + Verified GRN) or PO advance request."""

    __tablename__ = "vendor_bills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bill_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    vendor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendor_contractors.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    purchase_order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("purchase_orders.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    bill_type: Mapped[str] = mapped_column(
        String(24), default=VendorBillType.INVOICE.value, nullable=False
    )
    vendor_invoice_number: Mapped[str] = mapped_column(String(80), nullable=False)
    bill_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    invoiced_quantity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    base_amount: Mapped[float] = mapped_column(Float, nullable=False)
    gst_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tds_deducted: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    debit_note_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    advance_adjusted: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    net_payable: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=VendorBillStatus.PENDING_APPROVAL.value, index=True, nullable=False
    )
    approved_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    vendor = relationship("VendorContractor")
    purchase_order = relationship("PurchaseOrder")
    grn_links = relationship(
        "VendorBillGrn", back_populates="bill", cascade="all, delete-orphan"
    )
    payments = relationship(
        "VendorPayment", back_populates="bill", cascade="all, delete-orphan"
    )

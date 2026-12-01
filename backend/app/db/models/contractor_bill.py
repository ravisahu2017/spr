from datetime import date, datetime
from enum import Enum
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class ContractorBillType(str, Enum):
    """Type of contractor billing tranche."""

    MILESTONE_TRANCHE = "milestone_tranche"
    ADVANCE = "advance"
    FINAL_SETTLEMENT = "final_settlement"
    RETENTION_RELEASE = "retention_release"


class ContractorBillStatus(str, Enum):
    """Approval and payment state of a contractor bill."""

    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    REJECTED = "rejected"


class ContractorBill(TimestampMixin, Base):
    """Contractor bill linked to a work order and optional Sprint 1 floor milestone."""

    __tablename__ = "contractor_bills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bill_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    work_order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("contractor_work_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    vendor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendor_contractors.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    linked_milestone_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("project_milestones.id", ondelete="SET NULL"), index=True, nullable=True
    )
    bill_type: Mapped[str] = mapped_column(
        String(32), default=ContractorBillType.MILESTONE_TRANCHE.value, nullable=False
    )
    bill_date: Mapped[date] = mapped_column(Date, nullable=False)
    gross_amount: Mapped[float] = mapped_column(Float, nullable=False)
    retention_held: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    advance_adjusted: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    net_payable: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=ContractorBillStatus.PENDING_APPROVAL.value, index=True, nullable=False
    )
    approved_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    vendor = relationship("VendorContractor")
    work_order = relationship("ContractorWorkOrder")
    linked_milestone = relationship("ProjectMilestone")
    payments = relationship(
        "ContractorPayment",
        back_populates="bill",
        cascade="all, delete-orphan",
        order_by="ContractorPayment.id.asc()",
    )

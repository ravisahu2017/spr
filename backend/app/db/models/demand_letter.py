from datetime import date
from enum import Enum
from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class DemandLetterStatus(str, Enum):
    """Lifecycle status of a milestone-triggered payment demand letter."""

    ISSUED = "issued"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    CANCELLED = "cancelled"


class DemandLetter(TimestampMixin, Base):
    """Milestone-triggered or schedule-due payment demand raised for a booked unit."""

    __tablename__ = "demand_letters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    demand_number: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    unit_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("units.id", ondelete="CASCADE"), index=True, nullable=False
    )
    buyer_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("buyers.id", ondelete="SET NULL"), index=True, nullable=True
    )
    schedule_item_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("unit_payment_schedules.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    linked_milestone_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("project_milestones.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    milestone_label: Mapped[str] = mapped_column(String(150), nullable=False)
    demand_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    demand_amount: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default=DemandLetterStatus.ISSUED.value, index=True, nullable=False
    )
    issued_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    project = relationship("Project")
    unit = relationship("Unit")
    buyer = relationship("Buyer")
    schedule_item = relationship("UnitPaymentSchedule")
    linked_milestone = relationship("ProjectMilestone")
    issued_by = relationship("User")
    payments = relationship("BuyerPayment", back_populates="demand_letter")

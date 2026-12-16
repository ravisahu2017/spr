from datetime import date
from enum import Enum
from sqlalchemy import Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class ScheduleItemStatus(str, Enum):
    """Collection status of an assigned unit payment installment."""

    PENDING = "pending"
    DUE = "due"
    DEMANDED = "demanded"
    PAID = "paid"


class UnitPaymentSchedule(TimestampMixin, Base):
    """Concrete installment schedule generated for a unit from a Cost Sheet & Plan."""

    __tablename__ = "unit_payment_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    unit_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("units.id", ondelete="CASCADE"), index=True, nullable=False
    )
    cost_sheet_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("unit_cost_sheets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    template_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("payment_plan_templates.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(150), nullable=False)
    plan_type: Mapped[str] = mapped_column(String(24), nullable=False)
    percentage: Mapped[float] = mapped_column(Float, nullable=False)
    amount_due: Mapped[float] = mapped_column(Float, nullable=False)
    linked_milestone_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("project_milestones.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    construction_stage_name: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    days_from_booking: Mapped[int | None] = mapped_column(Integer, nullable=True)
    target_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), default=ScheduleItemStatus.PENDING.value, index=True, nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    cost_sheet = relationship("UnitCostSheet")
    template = relationship("PaymentPlanTemplate")
    linked_milestone = relationship("ProjectMilestone")
